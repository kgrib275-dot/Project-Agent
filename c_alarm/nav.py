"""공통 사이드바 네비게이션"""
import streamlit as st

_CSS = """
<style>
[data-testid="stSidebarNav"] { display: none !important; }
section[data-testid="stSidebar"] [data-testid="stPageLink"] {
    padding: 0 !important;
    margin: 1px 0 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a,
section[data-testid="stSidebar"] [data-testid="stPageLink-active"] a {
    color: #94A3B8 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    padding: 0.42rem 0.6rem !important;
    border-radius: 6px !important;
    transition: background 0.12s, color 0.12s !important;
    text-decoration: none !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background: rgba(255,255,255,0.06) !important;
    color: #F1F5F9 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink-active"] a {
    background: rgba(37,99,235,0.2) !important;
    color: #93C5FD !important;
}
</style>
"""


def render_nav() -> None:
    """사이드바 상단: NEW ALARM 타이틀 + 페이지 링크 + 구분선."""
    st.markdown(_CSS, unsafe_allow_html=True)
    st.markdown(
        "<div style='font-size:1.2rem;font-weight:900;color:#F8FAFC;"
        "letter-spacing:0.04em;padding:0.3rem 0 0.1rem'>NEW ALARM</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<hr style='border:none;border-top:1px solid #334155;margin:0.6rem 0 0.4rem'>",
        unsafe_allow_html=True,
    )
    st.page_link("app.py", label="대시보드", icon="🏠")
    st.page_link("pages/2_수집데이터.py", label="수집데이터", icon="📊")
    st.page_link("pages/1_설정.py", label="설정", icon="⚙️")
    st.markdown(
        "<hr style='border:none;border-top:1px solid #334155;margin:0.4rem 0 0.6rem'>",
        unsafe_allow_html=True,
    )
