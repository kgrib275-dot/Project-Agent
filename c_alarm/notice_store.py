"""공지 영구 저장소 — data/notices.json"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
NOTICES_PATH = DATA_DIR / "notices.json"


def _restore_date(n: dict) -> dict:
    if n.get("date_obj") is None:
        from crawler import _parse_date
        n["date_obj"] = _parse_date(n.get("date_str", ""), "%Y-%m-%d")
    return n


def load_notices() -> list:
    """저장된 공지 불러오기 (date_obj 복원 포함)."""
    DATA_DIR.mkdir(exist_ok=True)
    if not NOTICES_PATH.exists():
        return []
    try:
        raw = json.loads(NOTICES_PATH.read_text(encoding="utf-8"))
        return [_restore_date(n) for n in raw]
    except Exception:
        return []


def save_notices(notices: list) -> None:
    """공지 저장 (date_obj 제외하고 직렬화)."""
    DATA_DIR.mkdir(exist_ok=True)
    items = [{k: v for k, v in n.items() if k != "date_obj"} for n in notices]
    NOTICES_PATH.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def merge_notices(existing: list, fresh: list) -> tuple:
    """
    기존 공지 + 새 크롤링 결과 병합.
    Returns: (merged_all, truly_new)  — truly_new는 기존에 없던 항목만
    """
    seen = {(n["school"], n["link"]) for n in existing}
    truly_new = [n for n in fresh if (n["school"], n["link"]) not in seen]
    return existing + truly_new, truly_new
