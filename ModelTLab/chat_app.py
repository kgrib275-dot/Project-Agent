import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
sys.path.append(str(ROOT))

from mtl_utils import load_config

st.set_page_config(
    page_title="ModelTlab",
    page_icon="🧫",
    layout="wide",
)

st.markdown("""
<style>
[data-testid="stSidebarNav"],
[data-testid="stSidebarNav"] * { display: none !important; }

[data-testid="stSidebarUserContent"] {
    margin-top: 0 !important;
    padding-top: 0 !important;
}

.mtl-title {
    font-size: 22px;
    font-weight: 700;
    letter-spacing: -0.5px;
    padding: 1.2rem 1rem 1rem 1rem;
    border-bottom: 1px solid rgba(255,255,255,0.15);
    margin: 0 -1rem 0.6rem -1rem;
    display: block;
}

/* 버튼 내부 flex 컨테이너 좌측 정렬 (ModelFineLab과 동일) */
.st-emotion-cache-1lads1q,
[data-testid="stSidebarUserContent"] button > div {
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    width: 100% !important;
}

/* 사이드바 네비 버튼: 모든 항목을 동일한 st.button으로 렌더링해 위치 흔들림 방지,
   활성 항목은 아래 동적 스타일로 배경색만 다르게 입힌다 */
[data-testid="stSidebarUserContent"] button {
    text-align: left !important;
    justify-content: flex-start !important;
    background: transparent !important;
    border: none !important;
    border-radius: 8px !important;
    color: inherit !important;
    font-size: 16px !important;
    font-weight: 400 !important;
    padding: 0.6rem 1rem !important;
}
[data-testid="stSidebarUserContent"] button:hover {
    background: rgba(255,255,255,0.08) !important;
}
</style>
""", unsafe_allow_html=True)

if "cfg" not in st.session_state:
    st.session_state.cfg = load_config()
if "messages" not in st.session_state:
    st.session_state.messages = []

_NAV = [
    ("채팅", "pages/채팅.py", "🤖", "chat"),
    ("설정", "pages/설정.py", "⚙️", "settings"),
]

pg = st.navigation(
    [st.Page(path, title=title, icon=icon) for title, path, icon, _ in _NAV],
    position="hidden",
)

active_slug = next((slug for title, _, _, slug in _NAV if title == pg.title), "")

with st.sidebar:
    st.markdown('<span class="mtl-title">🧫&nbsp;&nbsp;ModelTlab</span>',
                unsafe_allow_html=True)

    # 활성 항목만 배경색을 입힌다 — DOM 구조는 항상 동일(st.button)하므로 위치는 고정됨
    st.markdown(f"""
    <style>
    .st-key-navbtn_{active_slug} button {{
        background: rgba(255,255,255,0.1) !important;
        font-weight: 500 !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    for title, path, icon, slug in _NAV:
        if st.button(f"{icon}  {title}", key=f"navbtn_{slug}", use_container_width=True):
            if title != pg.title:
                st.switch_page(path)

pg.run()
