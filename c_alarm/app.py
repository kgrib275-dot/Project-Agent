"""공지사항 알리미 — 라우터 & 공유 초기화"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import scheduler as _scheduler
from auth import check_access

st.set_page_config(
    page_title="공지 알리미",
    page_icon="🔔",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
/* ─ 전체 배경 ─ */
.stApp { background: #F1F5F9; }

/* ─ 사이드바 ─ */
section[data-testid="stSidebar"] > div:first-child {
    background: #0F172A;
    padding: 0 0 1.5rem;
}
section[data-testid="stSidebar"] * { color: #CBD5E1 !important; }
section[data-testid="stSidebar"] .stButton > button {
    background: #2563EB !important;
    color: #fff !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.6rem 0 !important;
    width: 100% !important;
    font-size: 0.95rem !important;
    letter-spacing: 0.02em;
    transition: background 0.15s;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: #1D4ED8 !important;
}

/* ─ 네비게이션 타이틀 (PolicyAgent 방식) ─ */
[data-testid="stSidebarNav"]::before {
    content: "🔔  공지 알리미";
    display: block;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: -0.5px;
    color: #F8FAFC;
    padding: 1.2rem 1rem 1rem 1rem;
    border-bottom: 1px solid rgba(255,255,255,0.15);
    margin-bottom: 0.4rem;
}

/* ─ 네비게이션 링크 ─ */
[data-testid="stSidebarNavLink"] {
    font-size: 16px !important;
    padding-top: 0.6rem !important;
    padding-bottom: 0.6rem !important;
}
[data-testid="stSidebarNavLink"] span {
    font-size: 16px !important;
}

/* ─ 컨텐츠 상단 패딩 ─ */
.block-container { padding-top: 42px !important; }

/* ─ 사이드바 스크롤 차단 ─ */
section[data-testid="stSidebar"] > div:first-child {
    overflow-y: hidden !important;
}

/* ─ 공유 컴포넌트 ─ */
.divider { height: 1px; background: #E2E8F0; margin: 1.2rem 0; }
</style>
""", unsafe_allow_html=True)

# ── 공유 초기화 ──────────────────────────────────────────────────────────────
check_access()

if "notices" not in st.session_state:
    from notice_store import load_notices as _load_notices
    st.session_state.notices = _load_notices()
for _k, _v in {"last_run": None, "teams_sent": None, "running": False}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

if "sched_init" not in st.session_state:
    _scheduler.apply_schedule()
    st.session_state.sched_init = True

# ── 네비게이션 ────────────────────────────────────────────────────────────────
pg = st.navigation([
    st.Page("pages/대시보드.py", title="대시보드", icon="🏠"),
    st.Page("pages/2_수집데이터.py", title="수집데이터", icon="📊"),
    st.Page("pages/3_배치로그.py", title="배치 로그", icon="📋"),
    st.Page("pages/1_설정.py", title="설정", icon="⚙️"),
])
pg.run()
