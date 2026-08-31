"""대시보드 페이지"""

import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

import settings as _settings
import scheduler as _scheduler
from config import UNIVERSITIES
from crawler import fetch_notices
from notifier import _build_payload, send_to_all

SCHOOL_BOARD_URL = {u["name"]: u["url"] for u in UNIVERSITIES}

# ── 페이지 CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stMetric"] {
    background: white;
    border-radius: 10px;
    padding: 1.1rem 1.25rem 0.9rem !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}
[data-testid="stMetricValue"] { font-size: 2.2rem !important; font-weight: 800 !important; color: #0F172A !important; }
[data-testid="stMetricLabel"] { font-size: 0.78rem !important; font-weight: 600 !important; color: #64748B !important; letter-spacing: 0.06em; text-transform: uppercase; }
[data-testid="stMetricDelta"] svg { display: none !important; }

[data-testid="stTabs"] button[role="tab"] {
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    color: #64748B !important;
    padding: 0.5rem 1.1rem !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: #2563EB !important;
    border-bottom: 3px solid #2563EB !important;
}

.school-header {
    display: flex; align-items: center; justify-content: space-between;
    background: white; border: 1px solid #E2E8F0;
    border-radius: 10px 10px 0 0; border-bottom: 2px solid #2563EB;
    padding: 0.75rem 1.1rem; margin-bottom: 0;
}
.school-header.match { border-bottom-color: #DC2626; }
.school-name-wrap { display: flex; align-items: center; gap: 0.6rem; }
.school-icon { font-size: 1rem; }
.school-name { font-size: 0.97rem; font-weight: 800; color: #0F172A; letter-spacing: -0.01em; }
.school-count { display: inline-block; background: #EFF6FF; color: #1D4ED8; font-size: 0.7rem; font-weight: 700; padding: 1px 8px; border-radius: 99px; }
.school-count.match { background: #FEF2F2; color: #B91C1C; }
.board-link {
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 0.78rem; font-weight: 600; color: #2563EB; text-decoration: none;
    background: #EFF6FF; border: 1px solid #BFDBFE; padding: 4px 12px; border-radius: 6px;
    transition: background 0.15s; white-space: nowrap;
}
.board-link:hover { background: #DBEAFE; color: #1D4ED8; }

.notice-card {
    background: white; border: 1px solid #E2E8F0; border-top: none;
    border-left: 3px solid #CBD5E1; padding: 0.85rem 1.1rem; margin-bottom: 0;
    transition: background 0.12s;
}
.notice-card.last { border-radius: 0 0 10px 10px; }
.notice-card:hover { background: #F8FAFC; }
.notice-card.match { border-left-color: #FCA5A5; background: #FFFBFB; }
.notice-card.match:hover { background: #FFF5F5; }
.notice-row { display: flex; align-items: flex-start; justify-content: space-between; gap: 1rem; }
.notice-body { flex: 1; min-width: 0; }
.notice-title { font-size: 0.91rem; font-weight: 600; color: #1E293B; line-height: 1.55; margin-bottom: 0.25rem; }
.notice-title a { color: #1E293B; text-decoration: none; }
.notice-title a:hover { color: #2563EB; }
.notice-meta { font-size: 0.73rem; color: #94A3B8; font-variant-numeric: tabular-nums; }
.kw-chip {
    display: inline-block; background: #FEF2F2; color: #DC2626;
    font-size: 0.67rem; font-weight: 700; padding: 1px 6px; border-radius: 99px;
    margin-left: 5px; border: 1px solid #FECACA; vertical-align: middle;
}
.goto-btn {
    display: inline-flex; align-items: center; flex-shrink: 0;
    font-size: 0.75rem; font-weight: 600; color: #475569; text-decoration: none;
    background: #F1F5F9; border: 1px solid #E2E8F0; padding: 5px 11px;
    border-radius: 6px; transition: all 0.12s; white-space: nowrap; margin-top: 2px;
}
.goto-btn:hover { background: #2563EB; color: white; border-color: #2563EB; }

.empty-box { text-align: center; padding: 3.5rem 1rem; color: #94A3B8; font-size: 0.9rem; }
.page-title { font-size: 1.45rem; font-weight: 800; color: #0F172A; letter-spacing: -0.02em; margin-bottom: 0.15rem; }
.page-sub { font-size: 0.83rem; color: #64748B; margin-bottom: 1.4rem; }
.section-label { font-size: 0.72rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #64748B; margin-bottom: 0.75rem; }
.teams-preview {
    background: #1E293B; border-radius: 8px; padding: 1.25rem 1.5rem;
    font-family: 'Consolas', 'Menlo', monospace; font-size: 0.78rem; color: #93C5FD;
    overflow-x: auto; white-space: pre; line-height: 1.65; margin-top: 0.5rem;
}
</style>
""", unsafe_allow_html=True)


# ── 기능 안내 dialog ──────────────────────────────────────────────────────────
@st.dialog("🏠 대시보드 기능 안내")
def _show_help():
    st.markdown("""
**대시보드**는 수집된 공지사항을 한눈에 확인하는 메인 화면입니다.

---
**📊 메트릭 카드 (상단 4개)**
| 항목 | 설명 |
|---|---|
| 총 수집 게시글 | 영구 저장된 전체 공지 수 |
| 오늘 자 공지 | 오늘 날짜 기준 수집된 공지 |
| 키워드 매칭 | 오늘 공지 중 설정 키워드 포함 건수 |
| Teams 전송 상태 | 마지막 전송 결과 |

---
**📑 3개 탭**
- **🚨 알림 대상** — 오늘 등록 + 설정 키워드 포함 공지 (빨간 하이라이트)
- **📅 오늘 공지** — 오늘 날짜 전체 공지 목록
- **📤 Teams 미리보기** — 실제 전송될 JSON 메시지 구조 확인

---
**💡 사용 흐름**
1. **설정** 페이지에서 크롤링 실행 또는 배치 스케줄 설정
2. 크롤링 완료 후 대시보드로 돌아오면 결과 자동 반영
3. 키워드 및 날짜 범위는 **설정 → 필터 설정** 에서 변경
    """)


# ── 헬퍼 ─────────────────────────────────────────────────────────────────────
def _is_today(n):
    d = n.get("date_obj")
    return d is not None and d.date() == date.today()


def _matched_keywords(title: str, keywords: list) -> list:
    t = title.upper()
    return [kw for kw in keywords if kw.upper() in t]


def _render_by_school(notice_list: list, keywords: list, is_match_view: bool = False):
    grouped = defaultdict(list)
    order = [u["name"] for u in UNIVERSITIES]
    for n in notice_list:
        grouped[n["school"]].append(n)

    for school in order:
        items = grouped.get(school)
        if not items:
            continue
        board_url = SCHOOL_BOARD_URL.get(school, "#")
        count = len(items)
        hdr_cls = "match" if is_match_view else ""
        cnt_cls = "match" if is_match_view else ""
        st.markdown(
            f'<div class="school-header {hdr_cls}">'
            f'<div class="school-name-wrap">'
            f'<span class="school-icon">🏫</span>'
            f'<span class="school-name">{school}</span>'
            f'<span class="school-count {cnt_cls}">{count}건</span>'
            f'</div>'
            f'<a href="{board_url}" target="_blank" class="board-link">공지 게시판 →</a>'
            f'</div>',
            unsafe_allow_html=True,
        )
        for idx, n in enumerate(items):
            kw_hits = _matched_keywords(n["title"], keywords)
            card_cls = "match" if (is_match_view or kw_hits) else ""
            last_cls = " last" if idx == len(items) - 1 else ""
            kw_chips = "".join(f'<span class="kw-chip">{k}</span>' for k in kw_hits)
            title_safe = n["title"].replace("<", "&lt;").replace(">", "&gt;")
            href = n["link"].replace("&", "&amp;")
            st.markdown(
                f'<div class="notice-card {card_cls}{last_cls}">'
                f'<div class="notice-row">'
                f'<div class="notice-body">'
                f'<div class="notice-title">{title_safe}{kw_chips}</div>'
                f'<div class="notice-meta">📅 {n["date_str"]}</div>'
                f'</div>'
                f'<a href="{href}" target="_blank" class="goto-btn">바로가기 →</a>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.markdown("<div style='height:1.1rem'></div>", unsafe_allow_html=True)


# ── 설정 로드 ─────────────────────────────────────────────────────────────────
_s = _settings.load()
keywords = _s.get("keywords", ["추가", "2차", "수시", "모집", "인공지능", "AI"])
date_range = _s.get("date_range", "오늘만")
_next_batch = _scheduler.get_next_run()


# ── 헤더 ─────────────────────────────────────────────────────────────────────
notices = st.session_state.notices

_col_t, _col_h = st.columns([10, 1.2])
with _col_t:
    st.markdown("<div class='page-title'>공지사항 알리미</div>", unsafe_allow_html=True)
with _col_h:
    st.markdown("<div style='height:0.3rem'></div>", unsafe_allow_html=True)
    if st.button("📋 기능 안내", use_container_width=True):
        _show_help()

_sub_parts = [f"기준: {date.today().strftime('%Y년 %m월 %d일')}"]
if st.session_state.last_run:
    _sub_parts.append(f"마지막 수집: {st.session_state.last_run}")
if _next_batch:
    _sub_parts.append(f"다음 배치: {_next_batch}")
st.markdown(
    f"<div class='page-sub'>한양대 · 성균관대 · 고려대 · 연세대 · 서강대"
    f"&nbsp;&nbsp;|&nbsp;&nbsp;{'&nbsp;&nbsp;|&nbsp;&nbsp;'.join(_sub_parts)}</div>",
    unsafe_allow_html=True,
)

# ── 날짜 필터 ─────────────────────────────────────────────────────────────────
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


today_notices = [n for n in notices if _is_today(n)]
matched_notices = [n for n in today_notices if _matched_keywords(n["title"], keywords)]

# ── 메트릭 ────────────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
c1.metric("총 수집 게시글", f"{len(notices):,}" if notices else "—")
c2.metric("오늘 자 공지", len(today_notices))
c3.metric("키워드 매칭", len(matched_notices))
_sent = st.session_state.teams_sent
c4.metric(
    "Teams 전송 상태",
    "전송 완료" if _sent == "success"
    else ("실패" if _sent == "error"
    else ("웹훅없음" if _sent == "no_webhook" else "대기")),
)

st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

# ── 빈 상태 ──────────────────────────────────────────────────────────────────
if not notices:
    st.markdown("""
    <div class="empty-box">
        <div style="font-size:2.5rem;margin-bottom:0.75rem">🎓</div>
        <div style="font-weight:700;font-size:1rem;color:#475569;margin-bottom:0.4rem">
            수집된 데이터가 없습니다
        </div>
        <div>사이드바의 <strong>크롤링 실행</strong> 버튼을 눌러 시작하세요.</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── 탭 ────────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs([
    f"🚨 알림 대상 ({len(matched_notices)})",
    f"📅 오늘 공지 ({len(today_notices)})",
    "📤 Teams 미리보기",
])

with tab1:
    if not matched_notices:
        st.markdown("""
        <div class="empty-box">
            <div style="font-size:2rem;margin-bottom:0.5rem">✅</div>
            오늘 자 키워드 매칭 공지가 없습니다.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(
            f"<div class='section-label'>오늘 등록 + 키워드 포함 — {len(matched_notices)}건</div>",
            unsafe_allow_html=True,
        )
        _render_by_school(matched_notices, keywords, is_match_view=True)

with tab2:
    if not today_notices:
        st.markdown(
            "<div class='empty-box'>오늘 자 공지가 없습니다.</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='section-label'>오늘({today.strftime('%m/%d')}) 등록된 공지 — {len(today_notices)}건</div>",
            unsafe_allow_html=True,
        )
        _render_by_school(today_notices, keywords)

with tab3:
    preview_target = matched_notices if matched_notices else today_notices[:3]
    if not preview_target:
        st.markdown(
            "<div class='empty-box'>미리보기할 공지가 없습니다.</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='section-label'>"
            f"{'알림 대상 공지' if matched_notices else '오늘 공지 상위 3건'} 기준 메시지 미리보기"
            f"</div>",
            unsafe_allow_html=True,
        )
        payload = _build_payload(preview_target)
        json_str = json.dumps(payload, ensure_ascii=False, indent=2)
        st.markdown(
            f"<div class='teams-preview'>{json_str}</div>",
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
        st.caption(
            "위 JSON이 Teams 채널로 전송됩니다. "
            "웹훅 URL 입력 후 사이드바 'Teams 전송' 버튼을 누르면 실제 전송됩니다."
        )
