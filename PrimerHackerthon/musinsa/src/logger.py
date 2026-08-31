"""
무신사 핏 매처 엔터프라이즈 텔레메트리 파이프라인

FitTelemetryLogger: 대규모 트래픽 환경에서의 블로킹 I/O 방지를 위해
JSONL Append 방식으로 로그를 적재. BigQuery 등 데이터웨어하우스에서
바로 파싱 가능한 스키마를 강제한다.
"""

import json
import os
import traceback
from datetime import datetime, timezone
from pathlib import Path


LOG_DIR = Path(os.environ.get("LOG_DIR", Path(__file__).parent.parent / "logs"))
TELEMETRY_LOG = LOG_DIR / "telemetry_data.jsonl"
ERROR_LOG = LOG_DIR / "error_telemetry.log"


class FitTelemetryLogger:
    """
    [질문-구매-반품] 인터랙션 지표를 JSONL로 적재하는 텔레메트리 클래스.

    설계 원칙:
      - Append-only 쓰기 → 동시성 부하 없음 (단일 프로세스 기준)
      - UTC ISO 8601 타임스탬프 강제 → 타임존 혼선 방지
      - 파라미터 누락/타입 오류 시 error_telemetry.log에 즉시 기록
    """

    def __init__(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)

    def _write_error(self, message: str) -> None:
        """에러 텔레메트리 로그에 즉시 기록."""
        timestamp = datetime.now(timezone.utc).isoformat()
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {message}\n")

    def log_interaction(
        self,
        session_id: str,
        user_id: str,
        product_id: str,
        user_query: str,
        matched_review_ids: list[str],
        is_purchased: int = 0,
        is_returned: int = 0,
    ) -> bool:
        """
        추천 인터랙션 결과를 JSONL 텔레메트리 로그로 적재.

        Args:
            session_id: 세션 식별자
            user_id: 유저 식별자
            product_id: 추천된 상품 ID
            user_query: 유저의 원문 질의
            matched_review_ids: 매칭된 후기 ID 목록
            is_purchased: 구매 여부 (0 또는 1)
            is_returned: 반품 여부 (0 또는 1)

        Returns:
            성공 시 True, 실패 시 False
        """
        # ── 입력 유효성 검증 ──
        try:
            if not isinstance(session_id, str) or not session_id.strip():
                raise TypeError("session_id는 비어있지 않은 문자열이어야 합니다.")
            if not isinstance(user_id, str) or not user_id.strip():
                raise TypeError("user_id는 비어있지 않은 문자열이어야 합니다.")
            if not isinstance(product_id, str) or not product_id.strip():
                raise TypeError("product_id는 비어있지 않은 문자열이어야 합니다.")
            if not isinstance(user_query, str):
                raise TypeError("user_query는 문자열이어야 합니다.")
            if not isinstance(matched_review_ids, list):
                raise TypeError("matched_review_ids는 리스트여야 합니다.")
            if is_purchased not in (0, 1):
                raise ValueError("is_purchased는 0 또는 1이어야 합니다.")
            if is_returned not in (0, 1):
                raise ValueError("is_returned는 0 또는 1이어야 합니다.")
        except (TypeError, ValueError) as e:
            self._write_error(f"[log_interaction] 파라미터 오류: {e}")
            return False

        # ── BigQuery 호환 JSONL 레코드 구성 ──
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "user_id": user_id,
            "product_id": product_id,
            "telemetry_input": {
                "user_query": user_query,
            },
            "telemetry_output": {
                "matched_review_ids": matched_review_ids,
            },
            # 추후 물류 DB와 CDC/Batch 연동을 위한 인터페이스 클로저
            "downstream_metrics": {
                "is_purchased": is_purchased,
                "is_returned": is_returned,
            },
        }

        # ── JSONL Append 적재 ──
        try:
            with open(TELEMETRY_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            return True
        except OSError as e:
            self._write_error(
                f"[log_interaction] 로그 파일 쓰기 실패: {e}\n{traceback.format_exc()}"
            )
            return False


# ── 단독 실행 시 동작 확인용 ──
if __name__ == "__main__":
    logger = FitTelemetryLogger()

    ok = logger.log_interaction(
        session_id="sess-test-001",
        user_id="user-42",
        product_id="MSS-PROD-9981",
        user_query="허벅지는 여유있고 밑단은 크롭하게 입고 싶어",
        matched_review_ids=["MSS-REV-001", "MSS-REV-005"],
        is_purchased=1,
        is_returned=0,
    )
    print(f"[Telemetry] 로그 적재 {'성공' if ok else '실패'} → {TELEMETRY_LOG}")
