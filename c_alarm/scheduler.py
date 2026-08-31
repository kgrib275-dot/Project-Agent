"""APScheduler 백그라운드 스케줄러 — 모듈 레벨 싱글톤."""

import atexit
import logging

from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None

_DAYS_MAP = {
    "all":     "*",
    "weekday": "mon-fri",
    "weekend": "sat,sun",
}


def _crawl_job() -> None:
    """스케줄 작업: 크롤링 → 증분 저장 → 신규 오늘 공지만 Teams 전송."""
    from datetime import date
    import settings as cfg
    from config import UNIVERSITIES
    from crawler import fetch_notices
    from notifier import send_to_all
    from notice_store import load_notices, save_notices, merge_notices
    from batch_log import append_log, make_entry

    entry_kwargs: dict = dict(
        triggered_by="scheduler",
        total=0, new_count=0, today_new=0,
        sent=0, webhooks_ok=0,
        status="ok", detail="",
    )
    try:
        s = cfg.load()
        webhooks = [w for w in s.get("webhooks", []) if w.get("enabled", True)]
        if not webhooks:
            logger.info("[스케줄러] 활성 웹훅 없음 — 건너뜀")
            entry_kwargs.update(status="skip", detail="활성 웹훅 없음")
            return

        today = date.today()
        fresh: list = []
        for univ in UNIVERSITIES:
            fresh.extend(fetch_notices(univ))

        existing = load_notices()
        merged, truly_new = merge_notices(existing, fresh)
        save_notices(merged)
        logger.info("[스케줄러] 신규 %d건 / 전체 %d건 저장", len(truly_new), len(merged))

        today_new = [n for n in truly_new if n.get("date_obj") and n["date_obj"].date() == today]
        webhooks_ok = 0
        if today_new:
            results = send_to_all(webhooks, today_new)
            webhooks_ok = sum(1 for r in results if r.get("ok"))
            logger.info("[스케줄러] 전송 완료: %s", results)
        else:
            logger.info("[스케줄러] 신규 공지 없음 — 전송 건너뜀")

        entry_kwargs.update(
            total=len(merged),
            new_count=len(truly_new),
            today_new=len(today_new),
            sent=len(today_new),
            webhooks_ok=webhooks_ok,
        )
    except Exception as e:
        logger.exception("[스케줄러] 오류: %s", e)
        entry_kwargs.update(status="error", detail=str(e))
    finally:
        append_log(make_entry(**entry_kwargs))


def get_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = BackgroundScheduler()
        _scheduler.start()
        atexit.register(lambda: _scheduler.shutdown(wait=False))
        logger.info("[스케줄러] 시작됨")
    return _scheduler


def _remove_crawl_jobs(scheduler: BackgroundScheduler) -> None:
    for job in scheduler.get_jobs():
        if job.id.startswith("crawl_job"):
            scheduler.remove_job(job.id)


def apply_schedule() -> None:
    """settings.json의 스케줄 설정을 스케줄러에 반영."""
    import settings as cfg
    s = cfg.load()
    sch_cfg = s.get("schedule", {})
    scheduler = get_scheduler()

    _remove_crawl_jobs(scheduler)

    if not sch_cfg.get("enabled"):
        return

    # times 파싱 (구버전 "time" 단일값 호환)
    times = sch_cfg.get("times", [sch_cfg.get("time", "09:00")])
    if isinstance(times, str):
        times = [times]

    # days → APScheduler day_of_week
    day_of_week = _DAYS_MAP.get(sch_cfg.get("days", "all"), "*")

    interval = sch_cfg.get("interval", "daily")

    if interval == "daily":
        registered = 0
        for i, time_str in enumerate(times):
            try:
                h, m = map(int, time_str.strip().split(":"))
                assert 0 <= h <= 23 and 0 <= m <= 59
            except Exception:
                logger.error("[스케줄러] 잘못된 시간 형식: %s", time_str)
                continue
            scheduler.add_job(
                _crawl_job, "cron",
                hour=h, minute=m,
                day_of_week=day_of_week,
                id=f"crawl_job_{i}",
            )
            registered += 1
            logger.info("[스케줄러] 매일 %02d:%02d (%s) 등록", h, m, sch_cfg.get("days", "all"))
        if registered == 0:
            logger.error("[스케줄러] 유효한 시간이 없어 등록 실패")

    elif interval == "hourly":
        try:
            minute = int(times[0].strip().split(":")[1]) if times else 0
        except Exception:
            minute = 0
        scheduler.add_job(
            _crawl_job, "cron",
            minute=minute,
            day_of_week=day_of_week,
            id="crawl_job_0",
        )
        logger.info("[스케줄러] 매시간 :%02d (%s) 등록", minute, sch_cfg.get("days", "all"))


def get_next_run() -> str | None:
    scheduler = get_scheduler()
    next_times = [
        job.next_run_time
        for job in scheduler.get_jobs()
        if job.id.startswith("crawl_job") and job.next_run_time
    ]
    if next_times:
        return min(next_times).strftime("%Y-%m-%d %H:%M")
    return None
