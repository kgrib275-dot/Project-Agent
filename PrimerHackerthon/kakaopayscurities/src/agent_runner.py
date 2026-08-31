"""
agent_runner.py
카카오페이증권 하이브리드 금융 에이전트 - 통합 실행 엔트리포인트

아키텍처 흐름:
  Step 1. 소비 텍스트 입력
  Step 2. 백엔드 Hard Filtering + 수치 연산 (vector_db_mock)
  Step 3. 정형 데이터 → Codex 컨텍스트 조립
  Step 4. 에이전틱 궤적 로깅 (logger)
"""

from __future__ import annotations

import json
import time

from vector_db_mock import (
    get_user_investment_profile,
    analyze_spending_and_match_stocks,
    get_cross_selling_benefit,
)
from logger import AgentLogger


def build_codex_context(
    user_id: str,
    spending_logs: list[str],
) -> dict:
    """
    백엔드 연산을 수행하고 Codex에 전달할 정형 컨텍스트를 반환한다.
    이 함수의 출력값을 LLM 프롬프트에 주입하면 SKILL.md 규칙에 따라 리포트가 생성된다.
    """
    profile = get_user_investment_profile(user_id)

    result = analyze_spending_and_match_stocks(
        spending_logs=spending_logs,
        risk_grade=profile.risk_grade,
        available_budget_krw=profile.available_budget_krw,
    )

    benefits = get_cross_selling_benefit(result.matched_sectors)

    context = {
        "user_id": profile.user_id,
        "user_name": profile.name,
        "risk_grade": profile.risk_grade,
        "risk_grade_verified": result.risk_grade_verified,
        "available_budget_krw": profile.available_budget_krw,
        "matched_sectors": result.matched_sectors,
        "portfolio": [
            {
                "ticker": s.ticker,
                "name": s.name,
                "sector": s.sector,
                "weight_pct": s.weight_pct,
                "weekly_budget": s.weekly_budget,
                "asset_class": s.asset_class,
            }
            for s in result.portfolio
        ],
        "total_weekly_budget": result.total_weekly_budget,
        "cross_selling_benefits": [
            {
                "sector": b.sector,
                "kakao_service": b.kakao_service,
                "benefit_description": b.benefit_description,
                "coupon_code": b.coupon_code,
            }
            for b in benefits
        ],
    }
    return context


def run_agent(user_id: str, spending_logs: list[str]) -> dict:
    """
    에이전트 전체 파이프라인을 실행하고 Codex 컨텍스트를 반환한다.
    로깅은 AgentLogger 컨텍스트 매니저가 자동 처리한다.
    """
    with AgentLogger(user_id=user_id) as logger:
        context = build_codex_context(user_id, spending_logs)

        logger.record(
            risk_grade_verified=context["risk_grade_verified"],
            input_spending_keywords=spending_logs,
            allocated_portfolio_array=context["portfolio"],
            cross_selling_target_group=[
                b["kakao_service"] for b in context["cross_selling_benefits"]
            ],
        )

    return context


# ---------------------------------------------------------------------------
# 로컬 실행 예시
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # 시뮬레이션: 카카오T 대리, 배달의민족, 넷플릭스를 자주 결제하는 유저
    sample_spending = ["카카오T 대리", "배달의민족", "넷플릭스 월정액"]

    context = run_agent(user_id="user_001", spending_logs=sample_spending)

    print("=" * 60)
    print("[Codex에 주입될 정형 컨텍스트 미리보기]")
    print("=" * 60)
    print(json.dumps(context, ensure_ascii=False, indent=2))
