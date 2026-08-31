"""
무신사 핏 매처 플러그인 통합 테스트
실행: python test_plugin.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from vector_db_mock import search_fit_reviews
from logger import FitTelemetryLogger

SEP = "=" * 60


def print_result(title: str, result: dict):
    print(f"\n{SEP}")
    print(f"[{title}]")
    print(SEP)
    if "error" in result:
        print(f"  ERROR: {result['error']}")
        return
    print(f"  1차 필터 통과: {result['filtered_count']}건")
    print(f"  폴백 적용: {result['fallback_used']}")
    print(f"  질의: {result['user_query']}")
    print(f"  매칭 결과 ({len(result['results'])}건):")
    for r in result["results"]:
        print(f"    - [{r['review_id']}] {r['product_name']}")
        print(f"      유사도: {r['similarity_score']}")
        print(f"      후기: {r['review_body'][:50]}...")


def test_normal():
    """정상 케이스: 키 175 / 몸무게 68 / 크롭 + 허벅지 여유"""
    result = search_fit_reviews(
        user_height=175,
        user_weight=68,
        user_query="허벅지는 여유있고 밑단은 크롭하게 입고 싶어",
        query_vector=[0.6, 0.65, 0.9, 0.7],
    )
    print_result("정상 케이스 — 키 175 / 몸무게 68 / 크롭핏", result)
    return result


def test_fallback():
    """폴백 케이스: 극단 체형으로 1차 필터 0건 → 오차 2배 재검색"""
    result = search_fit_reviews(
        user_height=190,
        user_weight=55,
        user_query="루즈하고 시원하게 입고 싶어",
        query_vector=[0.9, 0.5, 0.4, 0.3],
    )
    print_result("폴백 케이스 — 키 190 / 몸무게 55 (극단 체형)", result)
    return result


def test_invalid_input():
    """예외 케이스: 음수 키 / 문자열 몸무게"""
    print(f"\n{SEP}")
    print("[예외 케이스 A — 음수 키]")
    print(SEP)
    r = search_fit_reviews(user_height=-5, user_weight=70, user_query="테스트")
    print(f"  결과: {r}")

    print(f"\n{SEP}")
    print("[예외 케이스 B — 문자열 몸무게]")
    print(SEP)
    r = search_fit_reviews(user_height=175, user_weight="육십팔", user_query="테스트")
    print(f"  결과: {r}")


def test_logger(matched_ids: list[str]):
    """텔레메트리 로거 테스트"""
    print(f"\n{SEP}")
    print("[텔레메트리 로거 테스트]")
    print(SEP)
    logger = FitTelemetryLogger()
    ok = logger.log_interaction(
        session_id="test-sess-001",
        user_id="test-user-42",
        product_id="MSS-PROD-9981",
        user_query="허벅지는 여유있고 밑단은 크롭하게",
        matched_review_ids=matched_ids,
        is_purchased=1,
        is_returned=0,
    )
    print(f"  로그 적재: {'성공' if ok else '실패'}")

    log_path = os.path.join(os.path.dirname(__file__), "..", "logs", "telemetry_data.jsonl")
    log_path = os.path.normpath(log_path)
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as f:
            last_line = f.readlines()[-1]
        print(f"  저장 경로: {log_path}")
        print(f"  마지막 레코드:\n  {last_line.strip()}")

    # 잘못된 입력 테스트
    ok_bad = logger.log_interaction(
        session_id="",  # 빈 session_id
        user_id="u",
        product_id="p",
        user_query="q",
        matched_review_ids=[],
    )
    print(f"  빈 session_id 입력 → 실패 처리: {'정상' if not ok_bad else '비정상'}")


if __name__ == "__main__":
    print("\n무신사 멀티모달 핏 매처 - 통합 테스트 시작")

    normal_result = test_normal()
    test_fallback()
    test_invalid_input()

    matched = [r["review_id"] for r in normal_result.get("results", [])]
    test_logger(matched)

    print(f"\n{SEP}")
    print("테스트 완료")
    print(SEP)
