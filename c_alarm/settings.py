"""웹훅/스케줄 설정 관리 (settings.json)"""

import json
import os
from pathlib import Path

SETTINGS_PATH = Path(__file__).parent / "settings.json"

_DEFAULTS: dict = {
    "webhooks": [],
    "schedule": {
        "enabled": False,
        "times": ["09:00"],
        "interval": "daily",
        "days": "all",
    },
    "keywords": ["추가", "2차", "수시", "모집", "인공지능", "AI"],
    "date_range": "오늘만",
}


def load() -> dict:
    if not SETTINGS_PATH.exists():
        # 최초 실행: .env TEAMS_WEBHOOK_URL 자동 마이그레이션
        try:
            from dotenv import load_dotenv as _ld
            _ld(SETTINGS_PATH.parent / ".env")
            url = os.getenv("TEAMS_WEBHOOK_URL", "")
            data = {**_DEFAULTS}
            if url:
                data["webhooks"] = [{"name": "기본 웹훅", "url": url, "enabled": True}]
            save(data)
            return data
        except Exception:
            return {**_DEFAULTS}

    try:
        stored = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        merged = {**_DEFAULTS, **stored}
        # schedule 딕셔너리 deep merge (새 키 누락 방지)
        sch = {**_DEFAULTS["schedule"], **stored.get("schedule", {})}
        # 구버전 schedule.time → schedule.times 마이그레이션 + 잔여 키 정리
        if "time" in sch:
            if "times" not in sch:
                sch["times"] = [sch.pop("time")]
            else:
                del sch["time"]
        merged["schedule"] = sch
        return merged
    except Exception:
        return {**_DEFAULTS}


def save(data: dict) -> None:
    SETTINGS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
