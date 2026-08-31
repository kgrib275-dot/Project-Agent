"""
logger.py
카카오페이증권 하이브리드 금융 에이전트 - 에이전틱 궤적 로거

역할: 에이전트의 모든 판단 근거와 실행 결과를 JSONL 형식으로 파일 시스템에 적재.
      감사(Audit) 및 규제 대응(Compliance) 목적으로 변경 불가 append-only 방식으로 기록.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# 로그 파일 경로: 프로젝트 루트의 logs/agent_trace/ 하위에 날짜별 파일 생성
_LOG_DIR = Path(__file__).resolve().parent.parent / "logs" / "agent_trace"


def _ensure_log_dir() -> None:
    _LOG_DIR.mkdir(parents=True, exist_ok=True)


def _get_log_path() -> Path:
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    return _LOG_DIR / f"agent_trace_{today}.jsonl"


class AgentLogger:
    """
    에이전트 실행 1회당 1개의 JSONL 레코드를 기록한다.
    with 문으로 사용하면 실행 시간(agent_execution_time_ms)이 자동 계산된다.

    사용 예:
        with AgentLogger(user_id="user_001") as logger:
            result = analyze_spending_and_match_stocks(...)
            logger.record(
                risk_grade_verified=result.risk_grade_verified,
                input_spending_keywords=spending_logs,
                allocated_portfolio_array=[...],
                cross_selling_target_group=[...],
            )
    """

    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        self._start_ns: int = 0
        self._payload: dict[str, Any] = {}

    def __enter__(self) -> "AgentLogger":
        self._start_ns = time.perf_counter_ns()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        # 예외 발생 시에도 로그를 남기되 error 필드를 추가
        if exc_type is not None:
            self._payload["error"] = f"{exc_type.__name__}: {exc_val}"
        elapsed_ms = (time.perf_counter_ns() - self._start_ns) // 1_000_000
        self._payload["agent_execution_time_ms"] = elapsed_ms
        _write_log(self._payload)
        return False  # 예외를 억제하지 않음

    def record(
        self,
        risk_grade_verified: bool,
        input_spending_keywords: list[str],
        allocated_portfolio_array: list[dict],
        cross_selling_target_group: list[str],
        extra: dict[str, Any] | None = None,
    ) -> None:
        """
        에이전트 실행 결과를 내부 페이로드에 저장한다.
        __exit__ 시점에 실행 시간과 함께 JSONL로 기록된다.
        """
        self._payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": self.user_id,
            "risk_grade_verified": risk_grade_verified,
            "input_spending_keywords": input_spending_keywords,
            "allocated_portfolio_array": allocated_portfolio_array,
            "cross_selling_target_group": cross_selling_target_group,
            # agent_execution_time_ms 는 __exit__ 에서 채워진다
        }
        if extra:
            self._payload.update(extra)


def log_agent_execution(
    user_id: str,
    risk_grade_verified: bool,
    input_spending_keywords: list[str],
    allocated_portfolio_array: list[dict],
    cross_selling_target_group: list[str],
    agent_execution_time_ms: int,
    extra: dict[str, Any] | None = None,
) -> None:
    """
    컨텍스트 매니저 없이 단건으로 직접 로그를 기록할 때 사용하는 헬퍼 함수.
    실행 시간을 외부에서 측정하여 전달한다.
    """
    record: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": user_id,
        "risk_grade_verified": risk_grade_verified,
        "input_spending_keywords": input_spending_keywords,
        "allocated_portfolio_array": allocated_portfolio_array,
        "cross_selling_target_group": cross_selling_target_group,
        "agent_execution_time_ms": agent_execution_time_ms,
    }
    if extra:
        record.update(extra)
    _write_log(record)


def _write_log(record: dict[str, Any]) -> None:
    """JSONL 포맷으로 로그 파일에 append 기록한다."""
    _ensure_log_dir()
    log_path = _get_log_path()
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# 간단한 실행 예시 (직접 실행 시 동작 확인)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sample_portfolio = [
        {"ticker": "035720", "name": "카카오", "weight_pct": 40.0,
         "weekly_budget": [20000, 20000, 20000, 20000]},
        {"ticker": "KODEX미디어", "name": "KODEX 미디어&엔터테인먼트", "weight_pct": 35.0,
         "weekly_budget": [17500, 17500, 17500, 17500]},
    ]

    with AgentLogger(user_id="user_001") as logger:
        logger.record(
            risk_grade_verified=True,
            input_spending_keywords=["넷플릭스", "카카오T"],
            allocated_portfolio_array=sample_portfolio,
            cross_selling_target_group=["카카오웹툰", "카카오T"],
        )

    print(f"로그가 저장되었습니다: {_get_log_path()}")
