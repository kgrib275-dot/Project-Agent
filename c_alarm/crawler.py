"""
대학원 공지사항 크롤링 모듈
"""

import logging
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from config import REQUEST_HEADERS, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

_FALLBACK_DATE_FORMATS = [
    "%Y.%m.%d",
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y년 %m월 %d일",
    "%y.%m.%d",
    "%y-%m-%d",
]


def _parse_date(raw: str, primary_fmt: str) -> Optional[datetime]:
    raw = raw.strip()
    for fmt in [primary_fmt] + _FALLBACK_DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    logger.debug("날짜 파싱 실패: '%s'", raw)
    return None


def _build_absolute_url(base: str, href: str) -> str:
    if not href:
        return base
    if href.startswith("http"):
        return href
    return urljoin(base.rstrip("/") + "/", href.lstrip("/"))


def fetch_notices(university: dict) -> list[dict]:
    """
    단일 대학의 공지사항 파싱.
    에러 발생 시 빈 리스트 반환 (전체 프로세스 중단 없음).
    """
    name = university["name"]
    url = university["url"]

    try:
        resp = requests.get(url, headers=REQUEST_HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()

        encoding = university.get("encoding", "utf-8")
        if encoding.lower() in ("euc-kr", "cp949"):
            resp.encoding = encoding

        soup = BeautifulSoup(resp.text, "html.parser")
        rows = soup.select(university["list_selector"])

        if not rows:
            logger.warning(
                "[%s] 게시글 행 없음. 셀렉터 확인 필요: '%s'",
                name, university["list_selector"],
            )
            return []

        notices: list[dict] = []
        date_fmt = university.get("date_format", "%Y.%m.%d")
        link_base = university.get("link_base", url)
        link_selector = university.get("link_selector")

        for row in rows:
            # 제목 텍스트
            title_el = row.select_one(university["title_selector"])
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            if not title:
                continue

            # href: link_selector 우선, 없으면 title_selector 자체에서 추출
            if link_selector:
                link_el = row.select_one(link_selector)
                href = link_el.get("href", "") if link_el else ""
            else:
                href = title_el.get("href", "")
                if not href:
                    inner_a = title_el.find("a")
                    href = inner_a.get("href", "") if inner_a else ""

            link = _build_absolute_url(link_base, href) if href else url

            # 날짜
            date_el = row.select_one(university["date_selector"])
            if not date_el:
                continue
            date_str = date_el.get_text(strip=True)
            if not date_str:
                continue

            notices.append(
                {
                    "school": name,
                    "title": title,
                    "link": link,
                    "date_str": date_str,
                    "date_obj": _parse_date(date_str, date_fmt),
                }
            )

        logger.info("[%s] %d건 수집", name, len(notices))
        return notices

    except requests.exceptions.Timeout:
        logger.error("[%s] 타임아웃 (URL: %s)", name, url)
    except requests.exceptions.ConnectionError:
        logger.error("[%s] 연결 실패 - 사이트 다운 또는 네트워크 오류 (URL: %s)", name, url)
    except requests.exceptions.HTTPError as exc:
        logger.error("[%s] HTTP 오류: %s", name, exc)
    except Exception as exc:
        logger.error("[%s] 예기치 않은 오류: %s", name, exc, exc_info=True)

    return []
