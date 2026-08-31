"""수집데이터 페이지 — 영구 저장된 전체 공지 테이블"""

import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import streamlit as st

from config import UNIVERSITIES
import settings as cfg
from notice_store import load_notices
import ui_state as _ui

st.markdown("""
<style>
.page-title {
    font-size: 1.45rem;
    font-weight: 800;
    color: #0F172A;
    letter-spacing: -0.02em;
    margin-bottom: 0.15rem;
}
.page-sub { font-size: 0.83rem; color: #64748B; margin-bottom: 1.4rem; }
.section-label {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #64748B;
    margin-bottom: 0.75rem;
}
.empty-box {
    text-align: center;
    padding: 4rem 1rem;
    color: #94A3B8;
    font-size: 0.9rem;
}
</style>
""", unsafe_allow_html=True)


# ── 기능 안내 dialog ──────────────────────────────────────────────────────────
@st.dialog("📊 수집데이터 기능 안내")
def _show_help():
    st.markdown("""
**수집데이터** 페이지는 크롤링된 전체 공지를 영구 저장하고 표시합니다.

---
**💾 저장 방식**
- 공지는 `data/notices.json` 파일에 영구 저장됩니다.
- 재크롤링 시 **기존에 없는 항목만** 추가됩니다 (중복 없음).
- 중복 기준: 대학명 + 공지 링크 URL

---
**🔍 필터 기능**
| 필터 | 설명 |
|---|---|
| 제목 검색 | 공지 제목에서 텍스트 검색 |
| 학교 필터 | 특정 대학 공지만 표시 |
| 날짜 범위 | 오늘만 / 최근 3일 / 최근 7일 / 전체 |
| 키워드 필터 | 설정된 키워드 포함 여부로 필터링 |

---
**📋 테이블 컬럼**
- **학교** — 대학 이름
- **제목** — 공지 제목
- **날짜** — 게시 날짜
- **매칭 키워드** — 제목에 포함된 키워드 목록 (없으면 `-`)
- **링크** — 원문 바로가기 (클릭 가능)

---
**💡 참고**
- 크롤링은 **설정** 페이지 → 즉시 실행에서 수행합니다.
- Teams 알림은 **신규 항목**이 있을 때만 발송됩니다.
- 키워드는 **설정** 페이지 → 필터 설정에서 변경할 수 있습니다.
    """)


# ── 공지 로드 (영구 저장소에서) ───────────────────────────────────────────────
notices = load_notices()

# 세션 상태도 동기화
st.session_state.notices = notices

# ── 헤더 ─────────────────────────────────────────────────────────────────────
_col_t, _col_h = st.columns([10, 1.2])
with _col_t:
    st.markdown("<div class='page-title'>수집데이터</div>", unsafe_allow_html=True)
with _col_h:
    st.markdown("<div style='height:0.3rem'></div>", unsafe_allow_html=True)
    if st.button("📋 기능 안내", use_container_width=True):
        _show_help()

st.markdown(
    "<div class='page-sub'>크롤링된 전체 공지 목록 (영구 저장)</div>",
    unsafe_allow_html=True,
)

if not notices:
    st.markdown("""
    <div class="empty-box">
        <div style="font-size:2.5rem;margin-bottom:0.75rem">📭</div>
        <div style="font-weight:700;font-size:1rem;color:#475569;margin-bottom:0.4rem">
            수집된 데이터가 없습니다
        </div>
        <div>설정 페이지에서 <strong>크롤링 실행</strong> 버튼을 눌러 먼저 수집하세요.</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── 필터 (저장된 상태 복원) ───────────────────────────────────────────────────
_s = cfg.load()
_keywords = _s.get("keywords", [])
_dr_opts = ["전체", "오늘만", "최근 3일", "최근 7일"]
_kw_opts = ["전체", "키워드 포함", "키워드 미포함"]
_saved = _ui.load_page("수집데이터")

# 저장값 우선, 없으면 settings.json 기본값
_default_dr = _saved.get("date_range", _s.get("date_range", "오늘만"))
_default_dr = _default_dr if _default_dr in _dr_opts else "전체"
_default_search = _saved.get("search_q", "")
_default_schools = [
    s for s in _saved.get("school_filter", [])
    if s in [u["name"] for u in UNIVERSITIES]
]
_default_kw = _saved.get("kw_filter", "전체")
_default_kw = _default_kw if _default_kw in _kw_opts else "전체"

col_search, col_school, col_date, col_kw = st.columns([3, 2, 1.5, 1.5])

with col_search:
    search_q = st.text_input(
        "제목 검색",
        value=_default_search,
        placeholder="검색어를 입력하세요",
        label_visibility="collapsed",
    )

with col_school:
    school_filter = st.multiselect(
        "대학 필터",
        options=[u["name"] for u in UNIVERSITIES],
        default=_default_schools,
        placeholder="전체 대학",
        label_visibility="collapsed",
    )

with col_date:
    date_range = st.selectbox(
        "날짜 범위",
        _dr_opts,
        index=_dr_opts.index(_default_dr),
        label_visibility="collapsed",
    )

with col_kw:
    kw_filter = st.selectbox(
        "키워드 필터",
        _kw_opts,
        index=_kw_opts.index(_default_kw),
        label_visibility="collapsed",
    )

# 현재 필터 상태 저장 (매 렌더마다)
_ui.save_page("수집데이터", {
    "search_q": search_q,
    "school_filter": school_filter,
    "date_range": date_range,
    "kw_filter": kw_filter,
})

# ── 날짜 필터 적용 ────────────────────────────────────────────────────────────
today = date.today()
if date_range == "오늘만":
    cutoff = today
elif date_range == "최근 3일":
    cutoff = today - timedelta(days=2)
elif date_range == "최근 7일":
    cutoff = today - timedelta(days=6)
else:
    cutoff = None

def _in_range(n):
    if cutoff is None:
        return True
    d = n.get("date_obj")
    return d is not None and d.date() >= cutoff

def _matched_keywords(title: str) -> list:
    return [kw for kw in _keywords if kw.lower() in title.lower()]

display = [n for n in notices if _in_range(n)]
if search_q:
    display = [n for n in display if search_q.lower() in n["title"].lower()]
if school_filter:
    display = [n for n in display if n["school"] in school_filter]
if kw_filter == "키워드 포함":
    display = [n for n in display if _matched_keywords(n["title"])]
elif kw_filter == "키워드 미포함":
    display = [n for n in display if not _matched_keywords(n["title"])]

# ── 메트릭 ────────────────────────────────────────────────────────────────────
_kw_matched_count = sum(1 for n in display if _matched_keywords(n["title"]))
c1, c2, c3, c4 = st.columns(4)
c1.metric("전체 저장", f"{len(notices):,}")
c2.metric("필터 결과", f"{len(display):,}")
c3.metric("키워드 포함", f"{_kw_matched_count:,}")
c4.metric("대학 수", len({n["school"] for n in display}))

st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

# ── 테이블 ────────────────────────────────────────────────────────────────────
if not display:
    st.markdown(
        "<div class='empty-box'>검색 조건에 맞는 결과가 없습니다.</div>",
        unsafe_allow_html=True,
    )
    st.stop()

st.markdown(
    f"<div class='section-label'>{len(display)}건 표시 중</div>",
    unsafe_allow_html=True,
)

df = pd.DataFrame([
    {
        "학교": n["school"],
        "제목": n["title"],
        "날짜": n["date_str"],
        "매칭 키워드": ", ".join(_matched_keywords(n["title"])) or "-",
        "링크": n["link"],
    }
    for n in display
])

st.dataframe(
    df,
    column_config={
        "학교": st.column_config.TextColumn("학교", width=180),
        "제목": st.column_config.TextColumn("제목", width="large"),
        "날짜": st.column_config.TextColumn("날짜", width=100),
        "매칭 키워드": st.column_config.TextColumn("매칭 키워드", width=160),
        "링크": st.column_config.LinkColumn("링크", display_text="바로가기", width=90),
    },
    hide_index=True,
    use_container_width=True,
    height=min(48 + len(display) * 35, 600),
)
