import os
import gc
import json
import threading

import streamlit as st
import torch
import psutil
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

CPU_THREADS = os.cpu_count() or 4
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "mtl_config.json")
QUANT_CACHE_DIR = os.path.join(os.path.dirname(__file__), "quantized_cache")
FINETUNE_OUTPUTS_DIR = os.path.join(os.path.dirname(__file__), "finetune", "outputs")

DEFAULT_CONFIG = {
    "model": "",
    "adapter": None,  # 선택된 LoRA 어댑터 경로 (None = 베이스 모델 그대로)
    "system_prompt": "당신은 한국어 전용 AI 어시스턴트입니다.\n반드시 한국어로만 답변하세요. 영어, 힌디어, 일본어 등 다른 언어는 절대 사용하지 마세요.\n친절하고 명확하게 답변해주세요.",
    "max_new_tokens": 512,
    "temperature": 0.7,
    "web_search_enabled": False,
    "web_search_providers": ["duckduckgo"],
    "tavily_api_key": "",
    "weather_enabled": False,
    "weather_location": "서울",
}

WEB_SEARCH_PROVIDERS = [
    {"id": "duckduckgo", "label": "DuckDuckGo", "needs_key": False},
    {"id": "tavily", "label": "Tavily", "needs_key": True},
]

# ModelFineLab의 모델 테스트 6종을 허깅페이스 원본 모델로 매핑
MODEL_REGISTRY = [
    {"hf_id": "LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct", "label": "LG AI EXAONE 3.5 2.4B", "maker": "LG AI Research", "params_b": 2.4, "gated": False, "flag": "🇰🇷"},
    {"hf_id": "google/gemma-3-1b-it",                  "label": "Google Gemma 3 1B",      "maker": "Google",         "params_b": 1.0, "gated": True,  "flag": "🔵"},
    {"hf_id": "meta-llama/Llama-3.2-3B-Instruct",       "label": "Meta LLaMA 3.2 3B",       "maker": "Meta",           "params_b": 3.0, "gated": True,  "flag": "🔷"},
    {"hf_id": "microsoft/phi-2",                        "label": "Microsoft Phi-2 2.7B",  "maker": "Microsoft",     "params_b": 2.7, "gated": False, "flag": "🪟"},
    {"hf_id": "Qwen/Qwen2.5-3B-Instruct",                "label": "Alibaba Qwen 2.5 3B",     "maker": "Alibaba",       "params_b": 3.0, "gated": False, "flag": "🟠"},
    {"hf_id": "upstage/SOLAR-10.7B-Instruct-v1.0",       "label": "Upstage SOLAR 10.7B",     "maker": "Upstage",       "params_b": 10.7,"gated": False, "flag": "🇰🇷",
     "excluded_note": "fp32 로딩 피크가 약 43.8GB로 CPU 16GB 환경의 물리 RAM을 넘어서 항상 실패합니다. "
                       "이 방식(transformers fp32 로드 후 int8 동적 양자화)으로는 구동 불가 — "
                       "GGUF + llama.cpp 같은 별도 양자화 로더를 붙이기 전까지는 사용하지 않는 것을 권장합니다."},
]


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return {**DEFAULT_CONFIG, **json.load(f)}
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def est_ram_gb(params_b: float) -> float:
    # int8 동적 양자화 과정에서 순간적으로 fp32 전체(4 bytes/param)가 메모리에 올라간다
    # (양자화 완료 후에는 절반 이하로 줄지만, 로딩 시점 피크가 실제 위험 구간이다) + 오버헤드 여유치
    return round(params_b * 4 + 1.0, 1)


def available_ram_gb() -> float:
    return round(psutil.virtual_memory().available / (1024 ** 3), 1)


def total_ram_gb() -> float:
    return round(psutil.virtual_memory().total / (1024 ** 3), 1)


def is_feasible(params_b: float) -> bool:
    # 총 물리 RAM조차 fp32 로딩 피크를 못 버티면 available_ram 여유와 무관하게 항상 실패한다
    # (예: SOLAR 10.7B는 fp32 피크가 ~43.8GB라 16GB 머신에서는 절대 못 뜬다)
    return est_ram_gb(params_b) <= total_ram_gb()


@st.cache_data(ttl=30)
def get_cached_repo_ids():
    # repo 폴더가 캐시에 존재해도 게이트 인증 실패 등으로 config만 받아지고
    # 실제 가중치 파일이 없는 경우가 있으므로, 가중치 파일 존재 여부까지 확인한다.
    try:
        from huggingface_hub import scan_cache_dir
        info = scan_cache_dir()
        complete = set()
        for repo in info.repos:
            for rev in repo.revisions:
                names = {f.file_name for f in rev.files}
                if any(n.endswith((".safetensors", ".bin", ".gguf")) for n in names):
                    complete.add(repo.repo_id)
                    break
        return complete
    except Exception:
        return set()


def is_downloaded(hf_id: str) -> bool:
    return hf_id in get_cached_repo_ids()


def download_model(hf_id: str):
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id=hf_id, ignore_patterns=["*.bin", "*.pth", "*.h5", "*.msgpack"])
    get_cached_repo_ids.clear()


@st.cache_data(ttl=30)
def list_lora_adapters(hf_id: str):
    # finetune/outputs/<run_name>/adapter 형태로 저장된 학습 결과물을 스캔해,
    # adapter_config.json의 base_model_name_or_path가 이 hf_id와 일치하는 것만 후보로 노출한다.
    adapters = []
    if not os.path.isdir(FINETUNE_OUTPUTS_DIR):
        return adapters
    for run_name in sorted(os.listdir(FINETUNE_OUTPUTS_DIR)):
        adapter_dir = os.path.join(FINETUNE_OUTPUTS_DIR, run_name, "adapter")
        config_path = os.path.join(adapter_dir, "adapter_config.json")
        if not os.path.exists(config_path):
            continue
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                acfg = json.load(f)
        except Exception:
            continue
        if acfg.get("base_model_name_or_path") != hf_id:
            continue
        adapters.append({"run_name": run_name, "path": adapter_dir})
    return adapters


def _quant_cache_path(hf_id: str, adapter_path: str = None) -> str:
    suffix = "__" + os.path.basename(os.path.dirname(adapter_path)) if adapter_path else ""
    return os.path.join(QUANT_CACHE_DIR, hf_id.replace("/", "__") + suffix + ".pt")


@st.cache_resource(show_spinner=False)
def _load_model_cached(hf_id: str, adapter_path: str = None):
    # EXAONE 등 일부 모델은 커스텀 모델링 코드를 함께 받아야 로드된다
    tokenizer = AutoTokenizer.from_pretrained(hf_id, trust_remote_code=True)

    cache_path = _quant_cache_path(hf_id, adapter_path)
    if os.path.exists(cache_path):
        try:
            model = torch.load(cache_path, weights_only=False)
            model.eval()
            torch.set_num_threads(CPU_THREADS)
            return model, tokenizer
        except Exception:
            # 캐시 파일이 손상됐거나 버전 불일치 등으로 로드 실패 시 처음부터 다시 양자화한다
            pass

    model = AutoModelForCausalLM.from_pretrained(
        hf_id, dtype=torch.float32, low_cpu_mem_usage=True, trust_remote_code=True,
    )
    if adapter_path:
        # LoRA 어댑터를 베이스에 합쳐서 표준 AutoModelForCausalLM으로 되돌린다.
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter_path)
        model = model.merge_and_unload()
        # 이 머신에서 torch.quantization.quantize_dynamic이 세그폴트하는 것을 확인함
        # (LoRA와 무관, 베이스 모델도 동일하게 세그폴트 — 원인 미해결).
        # 어댑터 조합은 아직 양자화 캐시가 없어 매번 새로 양자화를 시도하게 되므로,
        # 결과 검증 단계에서는 fp32로 그대로 서빙한다 (속도 대신 안정성 우선).
    else:
        # 베이스 모델은 기존에 이미 만들어진 양자화 캐시가 있어 안전하게 계속 사용한다.
        model = torch.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
    model.eval()
    torch.set_num_threads(CPU_THREADS)

    os.makedirs(QUANT_CACHE_DIR, exist_ok=True)
    try:
        torch.save(model, cache_path)
    except Exception:
        pass  # 캐시 저장 실패해도 이번 세션 구동에는 지장 없음

    return model, tokenizer


def unload_model():
    # RAM이 16GB로 빠듯해 모델을 한 번에 하나만 메모리에 유지한다.
    # 서버가 켜져 있는 동안 같은 (모델, 어댑터) 조합을 재선택하면 캐시 재사용으로 로딩을 건너뛴다.
    prev = st.session_state.pop("_loaded_model_key", None)
    if prev:
        try:
            _load_model_cached.clear(*prev)
        except Exception:
            pass
    gc.collect()


def load_model(hf_id: str, adapter_path: str = None):
    entry = next((m for m in MODEL_REGISTRY if m["hf_id"] == hf_id), None)
    if entry and not is_feasible(entry["params_b"]):
        raise RuntimeError(
            f"{entry['label']}은(는) 성능상 배제된 모델입니다 "
            f"(fp32 로딩 피크 약 {est_ram_gb(entry['params_b'])}GB > 이 기기 RAM {total_ram_gb()}GB). "
            "설정 페이지에서 다른 모델을 선택해주세요."
        )

    key = (hf_id, adapter_path)
    if st.session_state.get("_loaded_model_key") == key:
        return _load_model_cached(*key)

    if st.session_state.get("_loaded_model_key"):
        unload_model()

    model, tokenizer = _load_model_cached(*key)
    st.session_state["_loaded_model_key"] = key
    return model, tokenizer


def web_search(query: str, providers: list, tavily_api_key: str = "", max_results: int = 5) -> str:
    results = []

    if "duckduckgo" in providers:
        try:
            from ddgs import DDGS
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")})
        except Exception:
            pass

    if "tavily" in providers and tavily_api_key:
        try:
            import requests
            resp = requests.post(
                "https://api.tavily.com/search",
                json={"api_key": tavily_api_key, "query": query, "max_results": max_results},
                timeout=10,
            )
            for r in resp.json().get("results", []):
                results.append({"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")})
        except Exception:
            pass

    seen, deduped = set(), []
    for r in results:
        if r["url"] in seen:
            continue
        seen.add(r["url"])
        deduped.append(r)

    if not deduped:
        return ""

    lines = [f"- {r['title']}: {r['snippet']} ({r['url']})" for r in deduped[:max_results]]
    return "다음은 실시간 웹 검색 결과입니다. 답변에 참고하고, 검색 결과에도 없는 내용은 모른다고 답하세요.\n" + "\n".join(lines)


def current_datetime_context() -> str:
    import datetime
    now = datetime.datetime.now()
    weekdays = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
    return f"현재 날짜와 시각: {now.year}년 {now.month}월 {now.day}일 ({weekdays[now.weekday()]}) {now.hour}시 {now.minute}분"


WMO_WEATHER_CODES = {
    0: "맑음", 1: "대체로 맑음", 2: "부분적으로 흐림", 3: "흐림",
    45: "안개", 48: "짙은 안개",
    51: "약한 이슬비", 53: "이슬비", 55: "강한 이슬비",
    61: "약한 비", 63: "비", 65: "강한 비",
    66: "약한 어는 비", 67: "강한 어는 비",
    71: "약한 눈", 73: "눈", 75: "강한 눈", 77: "싸락눈",
    80: "약한 소나기", 81: "소나기", 82: "강한 소나기",
    85: "약한 눈 소나기", 86: "강한 눈 소나기",
    95: "뇌우", 96: "우박을 동반한 뇌우", 99: "강한 우박을 동반한 뇌우",
}


KOREAN_CITY_ALIASES = {
    "서울": "Seoul", "부산": "Busan", "인천": "Incheon", "대구": "Daegu",
    "대전": "Daejeon", "광주": "Gwangju", "울산": "Ulsan", "수원": "Suwon",
    "제주": "Jeju", "성남": "Seongnam", "고양": "Goyang", "용인": "Yongin",
    "청주": "Cheongju", "전주": "Jeonju", "천안": "Cheonan", "안양": "Anyang",
}


def get_weather(location: str) -> str:
    import requests
    try:
        def geocode(name):
            r = requests.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": name, "count": 1, "language": "ko"}, timeout=10,
            ).json()
            return (r.get("results") or [None])[0]

        hit = geocode(location) or geocode(KOREAN_CITY_ALIASES.get(location, location))
        if not hit:
            return ""

        wx = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": hit["latitude"], "longitude": hit["longitude"],
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
                "timezone": "auto",
            }, timeout=10,
        ).json().get("current")
        if not wx:
            return ""

        desc = WMO_WEATHER_CODES.get(wx.get("weather_code"), "알 수 없음")
        name = hit.get("name", location)
        return (
            f"다음은 {name}의 실시간 날씨 정보입니다. 답변에 참고하세요.\n"
            f"- 날씨: {desc}\n"
            f"- 기온: {wx.get('temperature_2m')}°C\n"
            f"- 습도: {wx.get('relative_humidity_2m')}%\n"
            f"- 풍속: {wx.get('wind_speed_10m')}m/s"
        )
    except Exception:
        return ""


def _build_prompt_ids(tokenizer, messages):
    if tokenizer.chat_template:
        return tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, return_tensors="pt", return_dict=False
        )
    # Phi-2 등 chat template이 없는 모델을 위한 대체 포맷 (Phi-2 권장 포맷: "Instruct: ...\nOutput:")
    lines = []
    for m in messages:
        if m["role"] == "system":
            lines.append(m["content"])
        elif m["role"] == "user":
            lines.append(f"Instruct: {m['content']}")
        else:
            lines.append(f"Output: {m['content']}")
    lines.append("Output:")
    return tokenizer("\n".join(lines), return_tensors="pt").input_ids


def stream_generate(messages, max_new_tokens=512, temperature=0.7):
    key = st.session_state.get("_loaded_model_key")
    if not key:
        yield "⚠️ 모델이 로드되지 않았습니다. 설정에서 모델을 선택해주세요."
        return
    model, tokenizer = _load_model_cached(*key)

    input_ids = _build_prompt_ids(tokenizer, messages)
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
    gen_kwargs = dict(
        input_ids=input_ids,
        max_new_tokens=max_new_tokens,
        do_sample=temperature > 0,
        temperature=max(temperature, 0.01),
        streamer=streamer,
    )

    error_box = []

    def _run():
        try:
            with torch.no_grad():
                model.generate(**gen_kwargs)
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_box.append(str(e) or repr(e))
        finally:
            streamer.end()

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    for token in streamer:
        if token:
            yield token

    thread.join()
    if error_box:
        yield f"\n\n⚠️ 오류: {error_box[0]}"
