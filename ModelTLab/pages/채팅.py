import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.append(str(ROOT))

import streamlit as st
from mtl_utils import load_config, load_model, stream_generate, web_search, get_weather, current_datetime_context, MODEL_REGISTRY

if "cfg" not in st.session_state:
    st.session_state.cfg = load_config()
if "messages" not in st.session_state:
    st.session_state.messages = []

cfg = st.session_state.cfg

st.title("🤖 채팅")

if not cfg.get("model"):
    st.warning("설정 페이지에서 먼저 모델을 다운로드하고 선택해주세요.")
    st.stop()

active = next((m for m in MODEL_REGISTRY if m["hf_id"] == cfg["model"]), None)
label = active["label"] if active else cfg["model"]
hero_icon = active["flag"] if active else "🧫"
adapter_path = cfg.get("adapter")
if adapter_path:
    label += f" + 🧬 LoRA ({Path(adapter_path).parent.name})"

with st.sidebar:
    st.divider()
    st.caption(f"현재 모델: **{label}**")
    if st.button("🗑️ 대화 초기화", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if st.session_state.get("_loaded_model_key") != (cfg["model"], adapter_path):
    with st.spinner(f"{label} 로딩 중... (최초 로딩은 시간이 걸릴 수 있습니다)"):
        try:
            load_model(cfg["model"], adapter_path)
        except Exception as e:
            st.error(f"모델 로딩 실패: {e}")
            st.stop()

if not st.session_state.messages:
    st.markdown(f"""
    <div style="display:flex;flex-direction:column;align-items:center;
    justify-content:center;height:60vh;gap:0.4rem;text-align:center;">
        <div style="font-size:2.4rem">{hero_icon}</div>
        <div style="font-size:2rem;font-weight:500;letter-spacing:-0.03em;">무엇을 도와드릴까요?</div>
        <div style="font-size:0.85rem;opacity:0.35;margin-top:0.6rem;">{label}</div>
    </div>
    """, unsafe_allow_html=True)

for msg in st.session_state.messages:
    avatar = "🧑" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

if prompt := st.chat_input("메시지를 입력하세요..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)

    api_messages = [
        {"role": "system", "content": cfg["system_prompt"]},
        {"role": "system", "content": current_datetime_context()},
    ]

    if cfg.get("weather_enabled") and "날씨" in prompt:
        with st.spinner("날씨 조회 중..."):
            weather_context = get_weather(cfg.get("weather_location", "서울"))
        if weather_context:
            api_messages.append({"role": "system", "content": weather_context})

    if cfg.get("web_search_enabled") and cfg.get("web_search_providers"):
        with st.spinner("웹 검색 중..."):
            search_context = web_search(prompt, cfg["web_search_providers"], cfg.get("tavily_api_key", ""))
        if search_context:
            api_messages.append({"role": "system", "content": search_context})

    api_messages.extend(st.session_state.messages)

    with st.chat_message("assistant", avatar="🤖"):
        response = st.write_stream(
            stream_generate(api_messages, cfg["max_new_tokens"], cfg["temperature"])
        )

    st.session_state.messages.append({"role": "assistant", "content": response})
