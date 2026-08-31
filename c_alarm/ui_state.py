"""페이지별 UI 상태(필터 값 등) 영속화 — data/ui_state.json"""

import json
from pathlib import Path

_STATE_PATH = Path(__file__).parent / "data" / "ui_state.json"


def load_page(page: str) -> dict:
    """저장된 페이지 필터 상태 반환. 없으면 빈 dict."""
    try:
        if _STATE_PATH.exists():
            return json.loads(_STATE_PATH.read_text(encoding="utf-8")).get(page, {})
    except Exception:
        pass
    return {}


def save_page(page: str, state: dict) -> None:
    """페이지 필터 상태 저장 (None 값 제외)."""
    try:
        _STATE_PATH.parent.mkdir(exist_ok=True)
        all_state: dict = {}
        if _STATE_PATH.exists():
            all_state = json.loads(_STATE_PATH.read_text(encoding="utf-8"))
        all_state[page] = {k: v for k, v in state.items() if v is not None}
        _STATE_PATH.write_text(
            json.dumps(all_state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass
