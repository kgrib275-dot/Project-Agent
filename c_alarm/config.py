"""
대학원 공지 크롤러 설정 파일
각 대학 사이트를 직접 접속해 HTML 구조를 확인한 후 작성된 셀렉터입니다.
"""

import os
from dotenv import load_dotenv

load_dotenv()

TEAMS_WEBHOOK_URL: str = os.getenv("TEAMS_WEBHOOK_URL", "")

KEYWORDS: list[str] = ["추가", "2차", "수시", "모집", "인공지능", "AI"]

REQUEST_HEADERS: dict = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
}

REQUEST_TIMEOUT: int = 12

# ── 대학별 크롤링 설정 ──────────────────────────────────────────────────────
# link_selector : title_selector와 다른 요소에서 href를 가져올 때 사용 (선택)
#                 없으면 title_selector 자체에서 href 추출 시도
UNIVERSITIES: list[dict] = [
    {
        # HTML: ul.board-default-list > li > a(href) > span.subject(제목) + span.datetime(날짜)
        "name": "한양대 AI융합대학원",
        "url": "https://gsai.hanyang.ac.kr/front/community/notice",
        "encoding": "utf-8",
        "link_base": "https://gsai.hanyang.ac.kr",
        "list_selector": "ul.board-default-list > li",
        "title_selector": "span.subject",
        "link_selector": "a",
        "date_selector": "span.datetime",
        "date_format": "%Y-%m-%d",
    },
    {
        # HTML: ul.board-list-wrap > li > dl > dt > a(href+제목) / dd ul li:3(날짜)
        "name": "성균관대 정보통신대학원",
        "url": "https://gsic.skku.edu/gsic/notice.do",
        "encoding": "utf-8",
        "link_base": "https://gsic.skku.edu",
        "list_selector": "ul.board-list-wrap > li",
        "title_selector": "dt.board-list-content-title a",
        "date_selector": "dd.board-list-content-info ul li:nth-child(3)",
        "date_format": "%Y-%m-%d",
    },
    {
        # HTML: table.w tbody tr > td.txt_left > a(href+제목) / td:last-child(날짜)
        "name": "고려대 SW·AI융합대학원",
        "url": "https://gscit.korea.ac.kr/gscit/board/notice_master.do",
        "encoding": "utf-8",
        "link_base": "https://gscit.korea.ac.kr",
        "list_selector": "table.w tbody tr",
        "title_selector": "td.txt_left a",
        "date_selector": "td:last-child",
        "date_format": "%Y.%m.%d",
    },
    {
        # HTML: table tbody tr > td.td_subject > a(절대URL+제목) / td.td_datetime(날짜)
        "name": "연세대 정보대학원",
        "url": "https://gsi.yonsei.ac.kr/bbs/board.php?bo_table=sub6_1",
        "encoding": "utf-8",
        "link_base": "",  # 절대 URL 사용
        "list_selector": "table tbody tr",
        "title_selector": "td.td_subject a",
        "date_selector": "td.td_datetime",
        "date_format": "%Y-%m-%d",
    },
    {
        # HTML: div.board_list_wrap ul li > a.title(href+제목) / div.info span:2(날짜)
        "name": "서강대 AI·SW대학원",
        "url": "https://scc.sogang.ac.kr/front/cmsboardlist.do?siteId=gsinfo&bbsConfigFK=386",
        "encoding": "utf-8",
        "link_base": "https://scc.sogang.ac.kr",
        "list_selector": "div.board_list_wrap ul > li",
        "title_selector": "a.title",
        "date_selector": "div.info span:nth-child(2)",
        "date_format": "%Y.%m.%d",
    },
]
