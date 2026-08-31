"""IP 기반 접근 제어 — ALLOWED_IP 환경변수 기준으로 차단."""

import os


def _get_remote_ip() -> str | None:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        from streamlit.runtime import get_instance
        ctx = get_script_run_ctx()
        if ctx is None:
            return None
        info = get_instance()._session_mgr.get_session_info(ctx.session_id)
        if info is None:
            return None
        return info.client.request.remote_ip
    except Exception:
        return None


def check_access() -> None:
    """ALLOWED_IP 미설정이면 제한 없음. 설정된 경우 불일치 IP는 차단."""
    import streamlit as st
    allowed = os.getenv("ALLOWED_IP", "")
    if not allowed:
        return

    ip = _get_remote_ip()
    if ip is None or ip in ("127.0.0.1", "::1"):
        return  # 로컬 접속 허용

    if ip != allowed:
        st.markdown(
            f'<div style="text-align:center;padding:6rem 1rem;background:#F1F5F9;min-height:80vh">'
            f'<div style="font-size:3.5rem;margin-bottom:1.2rem">🚫</div>'
            f'<div style="font-size:1.5rem;font-weight:800;color:#0F172A;margin-bottom:0.5rem">'
            f'접근 거부</div>'
            f'<div style="font-size:0.88rem;color:#64748B">허용되지 않은 IP: {ip}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.stop()
