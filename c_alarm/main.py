"""
대학원 입학 공지 크롤러 — 진입점

실행:
    python main.py

동작 순서:
    1. 5개 대학 공지사항 수집 (에러 발생 대학은 건너뜀)
    2. 오늘 날짜 게시글만 1차 필터링
    3. 키워드 포함 게시글만 2차 필터링
    4. 필터링된 결과를 Teams 웹훅으로 전송
"""

import logging
import sys
from datetime import date

from config import KEYWORDS, TEAMS_WEBHOOK_URL, UNIVERSITIES
from crawler import fetch_notices
from notifier import send_teams_message

import io

_stdout_handler = logging.StreamHandler(io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True))
_stdout_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        _stdout_handler,
        logging.FileHandler("crawler.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ── 필터 함수 ──────────────────────────────────────────────────────────────

def _is_today(notice: dict) -> bool:
    """게시글 등록일이 오늘인지 확인."""
    d = notice.get("date_obj")
    return d is not None and d.date() == date.today()


def _has_keyword(notice: dict) -> bool:
    """제목에 KEYWORDS 중 하나라도 포함되는지 확인 (대소문자 무시)."""
    title_upper = notice.get("title", "").upper()
    return any(kw.upper() in title_upper for kw in KEYWORDS)


# ── 메인 파이프라인 ────────────────────────────────────────────────────────

def run() -> None:
    today = date.today()
    logger.info("=" * 55)
    logger.info("대학원 공지 크롤링 시작  /  기준 날짜: %s", today)
    logger.info("=" * 55)

    # Step 1: 전체 수집 (개별 대학 에러는 fetch_notices 내부에서 처리)
    all_notices: list[dict] = []
    for univ in UNIVERSITIES:
        notices = fetch_notices(univ)
        all_notices.extend(notices)

    logger.info("전체 수집: %d건", len(all_notices))

    # Step 2: 오늘 날짜 필터링
    today_notices = [n for n in all_notices if _is_today(n)]
    logger.info("오늘 자 공지: %d건", len(today_notices))

    # Step 3: 키워드 필터링
    filtered = [n for n in today_notices if _has_keyword(n)]
    logger.info("키워드 필터링 후 최종: %d건  (키워드: %s)", len(filtered), KEYWORDS)

    # 필터링 결과 콘솔 출력
    if filtered:
        logger.info("─" * 45)
        for n in filtered:
            logger.info("[%s] %s", n["school"], n["title"])
            logger.info("  → %s", n["link"])
        logger.info("─" * 45)

    # Step 4: Teams 전송
    success = send_teams_message(TEAMS_WEBHOOK_URL, filtered)

    if not success:
        logger.warning("Teams 전송에 실패했습니다. 로그를 확인하세요.")
        sys.exit(1)

    logger.info("완료.")


if __name__ == "__main__":
    run()
