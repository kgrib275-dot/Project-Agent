"""배치 로그 페이지 — 수집 실행 및 실행 이력 관리"""

import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import streamlit as st
import settings as cfg
from batch_log import append_log, clear_logs, load_logs, make_entry

st.markdown("""
<style>
.section-head {
    font-size: 1.05rem;
    font-weight: 800;
    color: #0F172A;
    letter-spacing: -0.01em;
    margin: 1.5rem 0 0.9rem;
    display: flex;
    align-items: center;
    gap: 0.4rem;
}
.divider { height: 1px; background: #E2E8F0; margin: 1.4rem 0; }

.metric-row {
    display: flex;
    gap: 1rem;
    margin-bottom: 1.2rem;
}
.metric-card {
    flex: 1;
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.85rem 1.1rem;
    text-align: center;
}
.metric-card .val {
    font-size: 1.6rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.15;
}
.metric-card .lbl {
    font-size: 0.72rem;
    color: #64748B;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-top: 0.15rem;
}

.log-tag {
    display: inline-block;
    font-size: 0.68rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 99px;
}
.log-tag.scheduler { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }
.log-tag.manual    { background: #F0FDF4; color: #15803D; border: 1px solid #BBF7D0; }
.log-tag.send      { background: #FFF7ED; color: #C2410C; border: 1px solid #FED7AA; }

.status-ok    { color: #15803D; font-weight: 700; }
.status-error { color: #DC2626; font-weight: 700; }
.status-skip  { color: #94A3B8; font-weight: 700; }
.status-no_new{ color: #64748B; }
</style>
""", unsafe_allow_html=True)


# ── 기능 안내 dialog ──────────────────────────────────────────────────────────
@st.dialog("📋 배치 로그 기능 안내")
def _show_help():
    st.markdown("""
**배치 로그** 페이지에서 수집 실행과 이력을 관리합니다.

---
**🚀 즉시 실행**
| 버튼 | 동작 |
|---|---|
| 🔄 크롤링 실행 | 크롤링 → 신규 항목만 저장 (전송 없음) |
| 📤 크롤링 + 전송 | 크롤링 → 신규 저장 → 오늘 신규만 Teams 전송 |

> 신규 기준: 대학명 + 공지 링크 URL이 기존에 없는 것만 추가

---
**📊 실행 이력**
- 스케줄러 자동 실행 및 수동 실행 내역을 최대 500건 기록
- **트리거**: 스케줄러 / 수동 / 수동+전송
- **상태**: 성공 / 오류 / 스킵(웹훅 없음)
- 로그는 `data/batch_log.json`에 저장됩니다

---
**🗑️ 로그 초기화**
- 오래된 실행 이력을 전체 삭제합니다 (공지 데이터는 유지)
    """)


# ── 페이지 제목 ──────────────────────────────────────────────────────────────
_col_t, _col_h = st.columns([10, 1.2])
with _col_t:
    st.markdown(
        "<div class='section-head' style='font-size:1.4rem;margin-top:0'>📋 배치 로그</div>",
        unsafe_allow_html=True,
    )
with _col_h:
    st.markdown("<div style='height:0.3rem'></div>", unsafe_allow_html=True)
    if st.button("📋 기능 안내", use_container_width=True):
        _show_help()

st.markdown(
    "<div style='font-size:0.82rem;color:#64748B;margin-bottom:1rem'>"
    "수집 즉시 실행 · 배치 실행 이력 확인</div>",
    unsafe_allow_html=True,
)

s = cfg.load()
active_wh = [w for w in s.get("webhooks", []) if w.get("enabled", True)]


# ══════════════════════════════════════════════════════════════════════════════
# 섹션 1: 즉시 실행
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-head'>🚀 즉시 실행</div>", unsafe_allow_html=True)

col_crawl, col_send = st.columns(2)

with col_crawl:
    if st.button("🔄 크롤링 실행", use_container_width=True):
        from config import UNIVERSITIES
        from crawler import fetch_notices
        from notice_store import load_notices, save_notices, merge_notices

        _all: list = []
        _prog = st.progress(0, text="크롤링 중...")
        try:
            for _i, _univ in enumerate(UNIVERSITIES):
                _prog.progress(_i / len(UNIVERSITIES), text=f"수집 중: {_univ['name']}")
                _all.extend(fetch_notices(_univ))
            _prog.progress(1.0, text="완료!")
            _prog.empty()

            _existing = load_notices()
            _merged, _truly_new = merge_notices(_existing, _all)
            save_notices(_merged)
            st.session_state.notices = _merged
            st.session_state.last_run = datetime.now().strftime("%Y-%m-%d %H:%M") + " 기준"
            st.session_state.teams_sent = None

            append_log(make_entry(
                triggered_by="manual",
                total=len(_merged),
                new_count=len(_truly_new),
                today_new=0,
                sent=0,
                webhooks_ok=0,
                status="ok",
            ))

            if _truly_new:
                st.success(f"신규 {len(_truly_new)}건 추가 — 전체 {len(_merged)}건 저장됨")
            else:
                st.info(f"신규 공지 없음 — 전체 {len(_merged)}건")
        except Exception as _e:
            _prog.empty()
            append_log(make_entry(
                triggered_by="manual",
                total=0, new_count=0, today_new=0,
                sent=0, webhooks_ok=0,
                status="error", detail=str(_e),
            ))
            st.error(f"오류: {_e}")

with col_send:
    if not active_wh:
        st.info("활성 웹훅 없음 — 설정 페이지에서 추가하세요")
    else:
        if st.button("📤 크롤링 + 전송", type="primary", use_container_width=True):
            from config import UNIVERSITIES
            from crawler import fetch_notices
            from notifier import send_to_all
            from notice_store import load_notices, save_notices, merge_notices

            _all2: list = []
            _prog2 = st.progress(0, text="크롤링 중...")
            try:
                for _i2, _univ2 in enumerate(UNIVERSITIES):
                    _prog2.progress(_i2 / len(UNIVERSITIES), text=f"수집 중: {_univ2['name']}")
                    _all2.extend(fetch_notices(_univ2))
                _prog2.progress(1.0, text="완료!")
                _prog2.empty()

                _existing2 = load_notices()
                _merged2, _truly_new2 = merge_notices(_existing2, _all2)
                save_notices(_merged2)
                st.session_state.notices = _merged2
                st.session_state.last_run = datetime.now().strftime("%Y-%m-%d %H:%M") + " 기준"

                _today = date.today()
                _today_new2 = [
                    n for n in _truly_new2
                    if n.get("date_obj") and n["date_obj"].date() == _today
                ]

                _wh_ok = 0
                st.markdown(
                    f"**수집:** 총 {len(_all2)}건 / 신규 {len(_truly_new2)}건 / "
                    f"오늘 신규 {len(_today_new2)}건"
                )
                if _today_new2:
                    _results = send_to_all(active_wh, _today_new2)
                    _wh_ok = sum(1 for r in _results if r.get("ok"))
                    for _r in _results:
                        _icon = "✅" if _r["ok"] else "❌"
                        st.markdown(f"- {_icon} **{_r['name']}** — {'전송 성공' if _r['ok'] else '전송 실패'}")
                else:
                    st.info("오늘 신규 공지 없음 — 전송하지 않았습니다.")

                append_log(make_entry(
                    triggered_by="manual_send",
                    total=len(_merged2),
                    new_count=len(_truly_new2),
                    today_new=len(_today_new2),
                    sent=len(_today_new2),
                    webhooks_ok=_wh_ok,
                    status="ok",
                ))
            except Exception as _e2:
                _prog2.empty()
                append_log(make_entry(
                    triggered_by="manual_send",
                    total=0, new_count=0, today_new=0,
                    sent=0, webhooks_ok=0,
                    status="error", detail=str(_e2),
                ))
                st.error(f"오류: {_e2}")


# ══════════════════════════════════════════════════════════════════════════════
# 섹션 2: 실행 이력
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
st.markdown("<div class='section-head'>📊 실행 이력</div>", unsafe_allow_html=True)

logs = load_logs()

# ── 메트릭 ──────────────────────────────────────────────────────────────────
total_runs   = len(logs)
ok_runs      = sum(1 for l in logs if l.get("status") == "ok")
total_new    = sum(l.get("new_count", 0) for l in logs)
total_sent   = sum(l.get("sent", 0) for l in logs)

m1, m2, m3, m4 = st.columns(4)
for col, val, lbl in [
    (m1, total_runs, "총 실행"),
    (m2, ok_runs,    "성공"),
    (m3, total_new,  "누적 신규"),
    (m4, total_sent, "누적 전송"),
]:
    with col:
        st.markdown(
            f"<div class='metric-card'>"
            f"<div class='val'>{val}</div>"
            f"<div class='lbl'>{lbl}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

# ── 필터 & 초기화 ─────────────────────────────────────────────────────────
_TRIGGER_LABELS = {
    "all": "전체",
    "scheduler": "스케줄러",
    "manual": "수동",
    "manual_send": "수동+전송",
}
_STATUS_LABELS = {
    "all": "전체",
    "ok": "성공",
    "error": "오류",
    "skip": "스킵",
}

fc1, fc2, fc3, fc_clear = st.columns([2, 2, 2, 1.5])
with fc1:
    sel_trigger = st.selectbox(
        "트리거",
        options=list(_TRIGGER_LABELS.keys()),
        format_func=lambda x: _TRIGGER_LABELS[x],
        label_visibility="collapsed",
    )
with fc2:
    sel_status = st.selectbox(
        "상태",
        options=list(_STATUS_LABELS.keys()),
        format_func=lambda x: _STATUS_LABELS[x],
        label_visibility="collapsed",
    )
with fc3:
    sel_limit = st.selectbox(
        "표시 건수",
        options=[50, 100, 200, 500],
        index=0,
        label_visibility="collapsed",
    )
with fc_clear:
    if st.button("🗑️ 로그 초기화", use_container_width=True):
        clear_logs()
        st.success("로그가 초기화되었습니다.")
        st.rerun()

# ── 필터 적용 ────────────────────────────────────────────────────────────
filtered = logs
if sel_trigger != "all":
    filtered = [l for l in filtered if l.get("triggered_by") == sel_trigger]
if sel_status != "all":
    filtered = [l for l in filtered if l.get("status") == sel_status]
filtered = filtered[:sel_limit]

# ── 테이블 렌더링 ─────────────────────────────────────────────────────────
if not filtered:
    st.markdown(
        "<div style='text-align:center;padding:3rem 1rem;color:#94A3B8;font-size:0.9rem'>"
        "실행 이력이 없습니다.</div>",
        unsafe_allow_html=True,
    )
else:
    _TRIGGER_KR = {
        "scheduler":   "스케줄러",
        "manual":      "수동",
        "manual_send": "수동+전송",
    }
    _STATUS_KR = {
        "ok":    "✅ 성공",
        "error": "❌ 오류",
        "skip":  "⏭ 스킵",
        "no_new":"— 신규없음",
    }

    rows = []
    for l in filtered:
        rows.append({
            "실행 시각":   l.get("ts", ""),
            "트리거":      _TRIGGER_KR.get(l.get("triggered_by", ""), l.get("triggered_by", "")),
            "전체 저장":   l.get("total", 0),
            "신규":        l.get("new_count", 0),
            "오늘 신규":   l.get("today_new", 0),
            "전송":        l.get("sent", 0),
            "웹훅 성공":   l.get("webhooks_ok", 0),
            "상태":        _STATUS_KR.get(l.get("status", ""), l.get("status", "")),
            "비고":        l.get("detail", ""),
        })

    df = pd.DataFrame(rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "실행 시각": st.column_config.TextColumn(width="medium"),
            "트리거":    st.column_config.TextColumn(width="small"),
            "전체 저장": st.column_config.NumberColumn(width="small"),
            "신규":      st.column_config.NumberColumn(width="small"),
            "오늘 신규": st.column_config.NumberColumn(width="small"),
            "전송":      st.column_config.NumberColumn(width="small"),
            "웹훅 성공": st.column_config.NumberColumn(width="small"),
            "상태":      st.column_config.TextColumn(width="small"),
            "비고":      st.column_config.TextColumn(width="large"),
        },
    )
    st.caption(f"총 {len(logs)}건 중 {len(filtered)}건 표시")
