import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.append(str(ROOT))

import streamlit as st
from mtl_utils import (
    load_config, save_config, MODEL_REGISTRY, WEB_SEARCH_PROVIDERS,
    is_downloaded, download_model, est_ram_gb, available_ram_gb,
    is_feasible, total_ram_gb, list_lora_adapters,
)

if "cfg" not in st.session_state:
    st.session_state.cfg = load_config()
cfg = st.session_state.cfg

st.title("⚙️ 설정")

avail = available_ram_gb()
st.caption(f"현재 사용 가능한 RAM: 약 **{avail} GB** (CPU 전용 환경)")

st.subheader("모델 다운로드 및 선택")
st.caption("허깅페이스에서 원본 모델을 직접 받아 로컬에서 구동합니다. (Ollama 미사용)")

for m in MODEL_REGISTRY:
    hf_id = m["hf_id"]
    need_ram = est_ram_gb(m["params_b"])
    excluded = not is_feasible(m["params_b"])
    downloaded = is_downloaded(hf_id)

    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 2, 2])
        with c1:
            st.markdown(f"**{m['flag']} {m['label']}**")
            st.caption(f"{m['maker']} · `{hf_id}` · {m['params_b']}B")
            if m["gated"]:
                st.caption("🔒 라이선스 동의 필요 — huggingface.co에서 모델 접근 승인 후, `huggingface-cli login`으로 로그인해야 다운로드됩니다.")
            if excluded:
                note = m.get("excluded_note", f"fp32 로딩 피크(약 {est_ram_gb(m['params_b'])}GB)가 이 기기 총 RAM을 초과해 항상 실패합니다.")
                st.caption(f"ℹ️ {note}")
        with c2:
            st.caption(f"예상 RAM: 약 {need_ram} GB")
            if excluded:
                st.error(f"이 기기 총 RAM {total_ram_gb()}GB로는 항상 실패", icon="🚫")
            elif need_ram > avail:
                st.warning("현재 여유 RAM 초과 위험", icon="⚠️")
        adapters = list_lora_adapters(hf_id) if downloaded and not excluded else []

        with c3:
            if excluded:
                st.button("🚫 성능상 배제 (미사용)", key=f"excluded_{hf_id}", use_container_width=True, disabled=True)
            elif downloaded:
                st.success("다운로드됨", icon="✅")
                if not adapters:
                    if st.button("선택", key=f"select_{hf_id}", use_container_width=True):
                        cfg["model"] = hf_id
                        cfg["adapter"] = None
                        save_config(cfg)
                        st.session_state.cfg = cfg
                        st.success(f"{m['label']} 선택됨")
                        st.rerun()
            else:
                if st.button("⬇️ 다운로드", key=f"dl_{hf_id}", use_container_width=True):
                    with st.spinner(f"{m['label']} 다운로드 중... (수 GB, 시간이 걸릴 수 있습니다)"):
                        try:
                            download_model(hf_id)
                            if is_downloaded(hf_id):
                                st.success("다운로드 완료")
                            else:
                                st.error(
                                    "다운로드가 끝났지만 가중치 파일이 확인되지 않았습니다. "
                                    "게이트 모델이라면 huggingface.co에서 라이선스 동의 후 "
                                    "`huggingface-cli login`으로 로그인했는지 확인해주세요."
                                )
                            st.rerun()
                        except Exception as e:
                            hint = (
                                " — 게이트 모델은 huggingface.co에서 라이선스 동의 후 "
                                "`huggingface-cli login`으로 로그인해야 합니다."
                                if m["gated"] else ""
                            )
                            st.error(f"다운로드 실패: {e}{hint}")

        if adapters:
            options = ["__base__"] + [a["run_name"] for a in adapters]
            labels = {"__base__": "베이스 모델 (파인튜닝 미적용)"}
            labels.update({a["run_name"]: f"🧬 LoRA: {a['run_name']}" for a in adapters})
            current_run = next(
                (a["run_name"] for a in adapters if a["path"] == cfg.get("adapter") and cfg.get("model") == hf_id),
                "__base__",
            )
            ac1, ac2 = st.columns([4, 2])
            with ac1:
                chosen = st.selectbox(
                    "구동 버전", options, index=options.index(current_run),
                    format_func=lambda k: labels[k], key=f"variant_{hf_id}", label_visibility="collapsed",
                )
            with ac2:
                if st.button("이 버전 적용", key=f"apply_variant_{hf_id}", use_container_width=True):
                    cfg["model"] = hf_id
                    cfg["adapter"] = None if chosen == "__base__" else next(a["path"] for a in adapters if a["run_name"] == chosen)
                    save_config(cfg)
                    st.session_state.cfg = cfg
                    st.success(f"{m['label']} — {labels[chosen]} 적용됨")
                    st.rerun()

st.divider()
st.subheader("현재 선택된 모델")
if cfg.get("model"):
    active = next((m for m in MODEL_REGISTRY if m["hf_id"] == cfg["model"]), None)
    if active:
        variant = f" + 🧬 LoRA ({Path(cfg['adapter']).parent.name})" if cfg.get("adapter") else ""
        st.info(f"{active['flag']} {active['label']}{variant} ({active['hf_id']})")
else:
    st.warning("아직 선택된 모델이 없습니다. 위에서 모델을 다운로드하고 선택해주세요.")

st.divider()
st.subheader("생성 설정")
system_prompt = st.text_area("시스템 프롬프트", value=cfg["system_prompt"], height=120)
c1, c2 = st.columns(2)
with c1:
    max_new_tokens = st.slider("최대 생성 토큰", 64, 2048, cfg["max_new_tokens"], step=64)
with c2:
    temperature = st.slider("temperature", 0.0, 1.5, cfg["temperature"], step=0.05)

st.divider()
st.subheader("웹 검색 (하이브리드)")
st.caption("모델이 모르는 최신 정보를 답변 전에 웹에서 찾아 함께 참고하게 합니다.")

web_search_enabled = st.toggle("웹 검색 사용", value=cfg.get("web_search_enabled", False))

provider_labels = {p["id"]: p["label"] for p in WEB_SEARCH_PROVIDERS}
selected_providers = st.multiselect(
    "사용할 검색 소스 (여러 개 선택 시 결과를 합쳐서 사용)",
    options=[p["id"] for p in WEB_SEARCH_PROVIDERS],
    default=cfg.get("web_search_providers", ["duckduckgo"]),
    format_func=lambda pid: provider_labels.get(pid, pid),
    disabled=not web_search_enabled,
)

tavily_api_key = cfg.get("tavily_api_key", "")
if "tavily" in selected_providers:
    tavily_api_key = st.text_input(
        "Tavily API 키", value=tavily_api_key, type="password",
        help="tavily.com에서 무료로 발급받을 수 있습니다.",
        disabled=not web_search_enabled,
    )
    if web_search_enabled and not tavily_api_key:
        st.warning("Tavily API 키가 없으면 이 소스는 건너뜁니다.", icon="⚠️")

st.divider()
st.subheader("날씨 조회")
st.caption("메시지에 '날씨'가 포함되면 Open-Meteo에서 실시간 날씨를 찾아 참고하게 합니다. (API 키 불필요)")

weather_enabled = st.toggle("날씨 조회 사용", value=cfg.get("weather_enabled", False))
weather_location = st.text_input(
    "기본 지역", value=cfg.get("weather_location", "서울"),
    disabled=not weather_enabled,
)

if st.button("저장", type="primary"):
    cfg["system_prompt"] = system_prompt
    cfg["max_new_tokens"] = max_new_tokens
    cfg["temperature"] = temperature
    cfg["web_search_enabled"] = web_search_enabled
    cfg["web_search_providers"] = selected_providers
    cfg["weather_enabled"] = weather_enabled
    cfg["weather_location"] = weather_location
    cfg["tavily_api_key"] = tavily_api_key
    save_config(cfg)
    st.session_state.cfg = cfg
    st.success("저장되었습니다.")
