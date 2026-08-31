"""배치 실행 로그 — data/batch_log.json"""

import json
from datetime import datetime
from pathlib import Path

_LOG_PATH = Path(__file__).parent / "data" / "batch_log.json"
_MAX_ENTRIES = 500


def _load_raw() -> list:
    if not _LOG_PATH.exists():
        return []
    try:
        return json.loads(_LOG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def load_logs() -> list:
    return _load_raw()


def append_log(entry: dict) -> None:
    logs = _load_raw()
    logs.insert(0, entry)
    if len(logs) > _MAX_ENTRIES:
        logs = logs[:_MAX_ENTRIES]
    _LOG_PATH.parent.mkdir(exist_ok=True)
    _LOG_PATH.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")


def clear_logs() -> None:
    _LOG_PATH.write_text("[]", encoding="utf-8")


def make_entry(
    *,
    triggered_by: str,
    total: int,
    new_count: int,
    today_new: int,
    sent: int,
    webhooks_ok: int,
    status: str,
    detail: str = "",
) -> dict:
    return {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "triggered_by": triggered_by,
        "total": total,
        "new_count": new_count,
        "today_new": today_new,
        "sent": sent,
        "webhooks_ok": webhooks_ok,
        "status": status,
        "detail": detail,
    }
