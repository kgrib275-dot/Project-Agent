"""설정 페이지 — 웹훅 관리 / 배치 스케줄 / 즉시 실행 / 서버 배포"""

import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env", override=True)

import streamlit as st
import settings as cfg
import scheduler as sch

ROOT = Path(__file__).parent.parent

st.markdown("""
<style>
/* ─ 웹훅 카드 ─ */
.wh-card {
    background: white;
    border: 1px solid #E2E8F0;
    border-left: 4px solid #2563EB;
    border-radius: 8px;
    padding: 0.85rem 1.1rem;
    margin-bottom: 0.6rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
}
.wh-card.disabled { border-left-color: #CBD5E1; opacity: 0.6; }
.wh-name {
    font-size: 0.92rem;
    font-weight: 700;
    color: #0F172A;
    min-width: 130px;
}
.wh-url {
    font-size: 0.76rem;
    color: #64748B;
    font-family: 'Consolas', monospace;
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.wh-badge {
    display: inline-block;
    font-size: 0.68rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 99px;
    white-space: nowrap;
}
.wh-badge.on  { background: #DCFCE7; color: #15803D; border: 1px solid #BBF7D0; }
.wh-badge.off { background: #F1F5F9; color: #94A3B8; border: 1px solid #E2E8F0; }

/* ─ 섹션 헤더 ─ */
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

/* ─ 스케줄 상태 박스 ─ */
.sch-status {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 0.8rem 1.1rem;
    font-size: 0.83rem;
    color: #475569;
    margin-top: 0.75rem;
}
.sch-status.active { border-left: 4px solid #2563EB; }
.sch-status.inactive { border-left: 4px solid #CBD5E1; }

/* ─ 즉시 실행 박스 ─ */
.instant-box {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 1.2rem 1.4rem;
}
</style>
""", unsafe_allow_html=True)


# ── 기능 안내 dialog ──────────────────────────────────────────────────────────
@st.dialog("⚙️ 설정 페이지 기능 안내")
def _show_settings_help():
    st.markdown("""
**설정** 페이지는 4개 섹션으로 구성됩니다.

---
**🔍 필터 설정**
- **키워드**: 대시보드 알림 탭에서 하이라이트할 단어 (쉼표 구분)
- **날짜 범위**: 대시보드 탭에 표시할 날짜 기준

---
**📡 Teams 웹훅 관리**
- Teams 수신자(채널)별 Power Automate 웹훅 URL 등록
- 토글로 개별 활성/비활성, 삭제 가능

---
**⏰ 배치 실행 설정**
- 지정 시간에 자동으로 크롤링 후 **신규 공지**만 전송
- 반복 주기: 매일(daily) 또는 매시간(hourly)

---
**🖥️ 서버 배포**
- SSH/SFTP로 원격 서버에 코드 업로드 + Streamlit 기동
- 최초 배포 시 venv 생성 및 패키지 설치 자동 수행
    """)


# ── 페이지 제목 ───────────────────────────────────────────────────────────────
_col_t, _col_h = st.columns([10, 1.2])
with _col_t:
    st.markdown("<div class='section-head' style='font-size:1.4rem;margin-top:0'>⚙️ 설정</div>", unsafe_allow_html=True)
with _col_h:
    st.markdown("<div style='height:0.3rem'></div>", unsafe_allow_html=True)
    if st.button("📋 기능 안내", use_container_width=True):
        _show_settings_help()
st.markdown("<div style='font-size:0.82rem;color:#64748B;margin-bottom:1rem'>키워드 · 날짜범위 · 웹훅 · 배치 스케줄 · 서버 배포</div>", unsafe_allow_html=True)

s = cfg.load()


# ══════════════════════════════════════════════════════════════════════════════
# 섹션 1: 필터 설정 (키워드 · 날짜 범위)
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-head'>🔍 필터 설정</div>", unsafe_allow_html=True)

col_kw, col_dr = st.columns([3, 2])

with col_kw:
    st.markdown("**필터링 키워드**")
    raw_kw = st.text_input(
        "키워드 (쉼표 구분)",
        value=", ".join(s.get("keywords", ["추가", "2차", "수시", "모집", "인공지능", "AI"])),
        placeholder="추가, 2차, 수시, 모집, AI",
        label_visibility="collapsed",
    )

with col_dr:
    st.markdown("**날짜 범위**")
    _dr_opts = ["오늘만", "최근 3일", "최근 7일", "전체"]
    _current_dr = s.get("date_range", "오늘만")
    date_range_sel = st.selectbox(
        "날짜 범위",
        _dr_opts,
        index=_dr_opts.index(_current_dr) if _current_dr in _dr_opts else 0,
        label_visibility="collapsed",
    )

if st.button("💾 필터 저장", type="primary"):
    new_kw = [k.strip() for k in raw_kw.split(",") if k.strip()]
    if not new_kw:
        st.error("키워드를 하나 이상 입력하세요.")
    else:
        s["keywords"] = new_kw
        s["date_range"] = date_range_sel
        cfg.save(s)
        st.success("필터 설정이 저장되었습니다.")
        st.rerun()

st.markdown(
    f"<div style='font-size:0.78rem;color:#64748B;margin-top:0.3rem'>"
    f"현재 키워드: {', '.join(s.get('keywords', []))} &nbsp;|&nbsp; "
    f"날짜 범위: {s.get('date_range', '오늘만')}</div>",
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════════════
# 섹션 2: 웹훅 관리
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
st.markdown("<div class='section-head'>📡 Teams 웹훅 관리</div>", unsafe_allow_html=True)

webhooks: list[dict] = s.get("webhooks", [])

if not webhooks:
    st.info("등록된 웹훅이 없습니다. 아래 폼에서 추가하세요.")
else:
    for i, wh in enumerate(webhooks):
        enabled = wh.get("enabled", True)
        card_cls = "" if enabled else " disabled"
        badge_cls = "on" if enabled else "off"
        badge_txt = "활성" if enabled else "비활성"
        url_display = wh.get("url", "")
        if len(url_display) > 65:
            url_display = url_display[:65] + "…"

        col_card, col_toggle, col_del = st.columns([8, 1.2, 1])
        with col_card:
            st.markdown(
                f'<div class="wh-card{card_cls}">'
                f'<span class="wh-name">{wh.get("name", f"웹훅 {i+1}")}</span>'
                f'<span class="wh-url">{url_display}</span>'
                f'<span class="wh-badge {badge_cls}">{badge_txt}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with col_toggle:
            new_state = st.toggle("활성", value=enabled, key=f"wh_toggle_{i}", label_visibility="collapsed")
            if new_state != enabled:
                s["webhooks"][i]["enabled"] = new_state
                cfg.save(s)
                st.rerun()
        with col_del:
            if st.button("삭제", key=f"wh_del_{i}", use_container_width=True):
                s["webhooks"].pop(i)
                cfg.save(s)
                st.rerun()

st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)
st.markdown("**새 웹훅 추가**")

with st.form("add_wh_form", clear_on_submit=True):
    col_name, col_url, col_add = st.columns([2, 6, 1.2])
    with col_name:
        wh_name = st.text_input("이름", placeholder="예: 홍길동", label_visibility="collapsed")
    with col_url:
        wh_url = st.text_input("URL", placeholder="https://default…powerplatform.com/…", label_visibility="collapsed")
    with col_add:
        submitted = st.form_submit_button("➕ 추가", use_container_width=True)

    if submitted:
        if wh_name.strip() and wh_url.strip():
            s["webhooks"].append({"name": wh_name.strip(), "url": wh_url.strip(), "enabled": True})
            cfg.save(s)
            st.success(f"'{wh_name}' 웹훅이 추가되었습니다.")
            st.rerun()
        else:
            st.error("이름과 URL을 모두 입력하세요.")


# ══════════════════════════════════════════════════════════════════════════════
# 섹션 3: 배치 설정
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
st.markdown("<div class='section-head'>⏰ 배치 실행 설정</div>", unsafe_allow_html=True)
st.markdown(
    "<div style='font-size:0.8rem;color:#64748B;margin-bottom:0.9rem'>"
    "지정된 시간에 자동으로 크롤링 후 <strong>신규 공지</strong>만 Teams로 전송합니다."
    "</div>",
    unsafe_allow_html=True,
)

sch_cfg = s.get("schedule", {})

_interval_opts  = ["daily", "hourly"]
_interval_labels = {"daily": "매일", "hourly": "매시간"}
_days_opts  = ["all", "weekday", "weekend"]
_days_labels = {"all": "전체", "weekday": "주중 (월~금)", "weekend": "주말 (토~일)"}

current_intv = sch_cfg.get("interval", "daily")
current_days = sch_cfg.get("days", "all")

# 현재 times 목록 → 슬래시 구분 문자열로 변환
_saved_times = sch_cfg.get("times", [sch_cfg.get("time", "09:00")])
if isinstance(_saved_times, str):
    _saved_times = [_saved_times]
_times_default = " / ".join(_saved_times)

col_en, col_intv, col_days, col_save = st.columns([1.5, 1.8, 2.2, 1.5])
with col_en:
    sch_enabled = st.toggle("스케줄 활성화", value=sch_cfg.get("enabled", False))
with col_intv:
    sch_interval = st.selectbox(
        "반복 주기",
        options=_interval_opts,
        index=_interval_opts.index(current_intv) if current_intv in _interval_opts else 0,
        format_func=lambda x: _interval_labels[x],
    )
with col_days:
    sch_days = st.selectbox(
        "실행 요일",
        options=_days_opts,
        index=_days_opts.index(current_days) if current_days in _days_opts else 0,
        format_func=lambda x: _days_labels[x],
    )
with col_save:
    st.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
    save_sch = st.button("💾 저장", use_container_width=True, type="primary", key="save_sch")

st.markdown("<div style='height:0.3rem'></div>", unsafe_allow_html=True)

if sch_interval == "daily":
    sch_times_raw = st.text_input(
        "실행 시간",
        value=_times_default,
        placeholder="09:00 / 14:00 / 18:00",
        help="여러 시간은 / 로 구분. 예: 09:00 / 14:00 / 18:00",
    )
else:
    sch_times_raw = st.text_input(
        "실행 분 (매시간 :XX분)",
        value=_times_default,
        placeholder="00:00",
        help="매시간 실행 시 분(minute)만 사용됩니다. 첫 번째 값의 분 기준.",
    )

if save_sch:
    # 시간 파싱 및 검증
    raw_parts = [t.strip() for t in sch_times_raw.replace(",", "/").split("/") if t.strip()]
    valid_times = []
    invalid = []
    for part in raw_parts:
        try:
            h, m = map(int, part.split(":"))
            assert 0 <= h <= 23 and 0 <= m <= 59
            valid_times.append(f"{h:02d}:{m:02d}")
        except Exception:
            invalid.append(part)

    if invalid:
        st.error(f"잘못된 시간 형식: {', '.join(invalid)} (HH:MM 형식이어야 합니다)")
    elif not valid_times:
        st.error("시간을 하나 이상 입력하세요.")
    else:
        s["schedule"] = {
            "enabled": sch_enabled,
            "times": valid_times,
            "interval": sch_interval,
            "days": sch_days,
        }
        cfg.save(s)
        sch.apply_schedule()
        st.success(
            f"저장 완료 — {_days_labels[sch_days]} {_interval_labels[sch_interval]} "
            f"{' / '.join(valid_times)}"
        )
        st.rerun()

next_run = sch.get_next_run()
if sch_enabled and next_run:
    st.markdown(
        f"<div class='sch-status active'>✅ 활성 — 다음 실행: <strong>{next_run}</strong></div>",
        unsafe_allow_html=True,
    )
elif sch_enabled:
    st.markdown(
        "<div class='sch-status active'>✅ 활성 — 저장 후 적용됩니다.</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        "<div class='sch-status inactive'>⏸ 비활성 — 스케줄을 켜고 저장하면 자동 실행됩니다.</div>",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# 섹션 4: 서버 배포
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
st.markdown("<div class='section-head'>🖥️ 서버 배포</div>", unsafe_allow_html=True)

_DEPLOY_HOST     = os.getenv("DEPLOY_HOST", "")
_DEPLOY_SSH_PORT = int(os.getenv("DEPLOY_SSH_PORT", "9922"))
_DEPLOY_USER     = os.getenv("DEPLOY_USER", "")
_DEPLOY_PASS     = os.getenv("DEPLOY_PASS", "")
_DEPLOY_REMOTE   = os.getenv("DEPLOY_REMOTE", f"/home/{os.getenv('DEPLOY_USER', '')}/c_alarm")
_DEPLOY_PORT     = int(os.getenv("DEPLOY_PORT", "9999"))

_UPLOAD_SUFFIXES    = {".py", ".toml", ".txt", ".md", ".sh"}
_UPLOAD_DIRS        = {"pages", ".streamlit", "scripts"}
_UPLOAD_ROOT_EXTRAS = {".env", "settings.json"}
_SFTP_SKIP          = {"__pycache__", ".git", "venv"}


def _ssh_connect():
    import paramiko
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(_DEPLOY_HOST, port=_DEPLOY_SSH_PORT,
                username=_DEPLOY_USER, password=_DEPLOY_PASS, timeout=15)
    return ssh


def _ssh_run(ssh, cmd: str, timeout: int = 120):
    _, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    rc = stdout.channel.recv_exit_status()
    return stdout.read().decode(), stderr.read().decode(), rc


def _sftp_mkdir_p(sftp, remote: str):
    parts = remote.strip("/").split("/")
    cur = ""
    for p in parts:
        cur += "/" + p
        try:
            sftp.stat(cur)
        except OSError:
            try:
                sftp.mkdir(cur)
            except OSError:
                pass


def _sftp_upload_dir(sftp, local_dir: Path, remote_dir: str, log):
    _sftp_mkdir_p(sftp, remote_dir)
    for item in sorted(local_dir.iterdir()):
        if item.name in _SFTP_SKIP or item.suffix == ".pyc":
            continue
        remote_item = f"{remote_dir}/{item.name}"
        if item.is_dir():
            _sftp_upload_dir(sftp, item, remote_item, log)
        else:
            sftp.put(str(item), remote_item)
            log(f"↑ {item.relative_to(ROOT)}")


def _start_streamlit(ssh, log):
    script = f"{_DEPLOY_REMOTE}/scripts/start_server.sh"
    cmd = (
        f"sed -i 's/\\r$//' {script} 2>/dev/null || true; "
        f"chmod +x {script}; "
        f"APP_ROOT={_DEPLOY_REMOTE} APP_PORT={_DEPLOY_PORT} bash {script}"
    )
    out, err, rc = _ssh_run(ssh, cmd, timeout=30)
    text = (out + err).strip()
    if rc == 0 and "NOT_LISTENING" not in text:
        log(f"🟢 Streamlit 기동 완료")
        log(f"접속 주소: http://{_DEPLOY_HOST}:{_DEPLOY_PORT}")
    else:
        log(f"🔴 기동 실패:\n{text[-500:]}")


def _deploy():
    log_box = st.empty()
    lines: list = []

    def log(msg):
        lines.append(msg)
        log_box.code("\n".join(lines[-60:]), language=None)

    try:
        log(f"SSH 연결 중... {_DEPLOY_USER}@{_DEPLOY_HOST}:{_DEPLOY_SSH_PORT}")
        ssh = _ssh_connect()
        log("✅ SSH 연결 완료")

        out, _, _ = _ssh_run(ssh, f"test -d {_DEPLOY_REMOTE}/venv && echo YES || echo NO")
        first_deploy = out.strip() != "YES"

        sftp = ssh.open_sftp()
        _ssh_run(ssh, f"mkdir -p {_DEPLOY_REMOTE}")

        log("\n--- 코드 업로드 ---")
        for item in sorted(ROOT.iterdir()):
            if item.is_file() and (item.suffix in _UPLOAD_SUFFIXES or item.name in _UPLOAD_ROOT_EXTRAS):
                sftp.put(str(item), f"{_DEPLOY_REMOTE}/{item.name}")
                log(f"↑ {item.name}")
        for dir_name in _UPLOAD_DIRS:
            local_sub = ROOT / dir_name
            if local_sub.exists():
                _sftp_upload_dir(sftp, local_sub, f"{_DEPLOY_REMOTE}/{dir_name}", log)
        log("✅ 코드 업로드 완료")
        sftp.close()

        if first_deploy:
            log("\n--- 가상환경 설치 (최초 1회) ---")
            out, err, rc = _ssh_run(ssh, f"python3 -m venv {_DEPLOY_REMOTE}/venv", timeout=60)
            log("✅ venv 생성" if rc == 0 else f"❌ venv 실패: {err.strip()}")
            pip = f"{_DEPLOY_REMOTE}/venv/bin/pip"
            req = f"{_DEPLOY_REMOTE}/requirements.txt"
            log("패키지 설치 중... (수분 소요)")
            out, err, rc = _ssh_run(
                ssh,
                f"{pip} install --upgrade pip && {pip} install -r {req}",
                timeout=600,
            )
            log("✅ 패키지 설치 완료" if rc == 0 else f"❌ 설치 실패:\n{err.strip()[-400:]}")

        log("\n--- Streamlit 기동 ---")
        _start_streamlit(ssh, log)
        ssh.close()

    except Exception as e:
        log(f"\n❌ 배포 오류: {e}")


if not _DEPLOY_HOST:
    st.info(".env에 DEPLOY_HOST 등 배포 설정이 없습니다.")
else:
    st.caption(
        f"대상: `{_DEPLOY_USER}@{_DEPLOY_HOST}:{_DEPLOY_PORT}` "
        f"(SSH: {_DEPLOY_SSH_PORT}) → `{_DEPLOY_REMOTE}`"
    )
    col_dep, col_svc = st.columns(2)
    with col_dep:
        if st.button("🚀 서버에 배포", type="primary", use_container_width=True):
            _deploy()
    with col_svc:
        if st.button("🔄 Streamlit 재시작", use_container_width=True):
            log_box2 = st.empty()
            lines2: list = []
            try:
                ssh2 = _ssh_connect()
                def _log2(m):
                    lines2.append(m)
                    log_box2.code("\n".join(lines2), language=None)
                _start_streamlit(ssh2, _log2)
                ssh2.close()
            except Exception as e:
                st.error(f"재시작 오류: {e}")
