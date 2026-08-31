"""
Microsoft Teams 알림 모듈
- Legacy Connector Card (MessageCard) 형식 사용
- 각 공지를 Section으로 구성하여 가독성 확보
"""

import logging
from typing import List

import requests

logger = logging.getLogger(__name__)

_SEND_TIMEOUT = 15  # seconds


def _build_payload(notices: List[dict]) -> dict:
    """
    Teams MessageCard JSON 페이로드 생성.

    출력 예시 (Teams 렌더링):
        📢 [공지사항 알림]
        총 N건의 공지가 등록되었습니다.

        ── 고려대 SW·AI융합대학원  |  2026.06.29 ──
        📌 2026학년도 후기 추가모집(2차) 안내
        [바로가기 →]
    """
    sections = []
    for n in notices:
        sections.append(
            {
                "activityTitle": f"**{n['school']}**  |  {n['date_str']}",
                "activityText": f"📌 {n['title']}",
                "potentialAction": [
                    {
                        "@type": "OpenUri",
                        "name": "바로가기 →",
                        "targets": [{"os": "default", "uri": n["link"]}],
                    }
                ],
            }
        )

    return {
        "@type": "MessageCard",
        "@context": "http://schema.org/extensions",
        "themeColor": "0076D7",
        "summary": f"공지사항 {len(notices)}건",
        "title": "📢 [공지사항 알림]",
        "text": f"총 **{len(notices)}건**의 공지사항이 등록되었습니다.",
        "sections": sections,
    }


def send_teams_message(webhook_url: str, notices: List[dict]) -> bool:
    """
    Teams 웹훅으로 메시지 전송.

    Args:
        webhook_url: 환경변수 TEAMS_WEBHOOK_URL 값
        notices    : 필터링 완료된 공지 리스트

    Returns:
        True  → 전송 성공 (또는 전송 대상 없음)
        False → 전송 실패
    """
    if not webhook_url:
        logger.error("TEAMS_WEBHOOK_URL 미설정. .env 파일을 확인하세요.")
        return False

    if not notices:
        logger.info("전송할 공지사항이 없습니다.")
        return True

    payload = _build_payload(notices)

    try:
        resp = requests.post(
            webhook_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=_SEND_TIMEOUT,
        )
        resp.raise_for_status()
        logger.info("Teams 전송 성공 (%d건)", len(notices))
        return True
    except requests.exceptions.HTTPError as exc:
        logger.error("Teams HTTP 오류: %s  응답: %s", exc, exc.response.text[:200])
    except requests.exceptions.ConnectionError:
        logger.error("Teams 웹훅 연결 실패. URL을 확인하세요.")
    except requests.exceptions.Timeout:
        logger.error("Teams 웹훅 요청 타임아웃.")
    except Exception as exc:
        logger.error("Teams 전송 중 예기치 않은 오류: %s", exc, exc_info=True)

    return False


def send_to_all(webhooks: list[dict], notices: list[dict]) -> list[dict]:
    """등록된 활성 웹훅 전체로 메시지 전송. 결과 리스트 반환."""
    if not notices:
        return []
    results = []
    for wh in [w for w in webhooks if w.get("enabled", True)]:
        ok = send_teams_message(wh["url"], notices)
        results.append({"name": wh.get("name", "unnamed"), "ok": ok})
    return results
