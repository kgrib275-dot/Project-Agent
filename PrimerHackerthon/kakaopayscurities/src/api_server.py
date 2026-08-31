"""
api_server.py
카카오페이증권 하이브리드 금융 에이전트 - FastAPI 백엔드 서버

Codex 플러그인(plugin.json)에 정의된 엔드포인트를 노출한다.
LLM은 이 서버를 HTTP로 호출하여 수치 연산 결과를 받아 리포트를 렌더링한다.
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from vector_db_mock import (
    get_user_investment_profile,
    analyze_spending_and_match_stocks,
    get_cross_selling_benefit,
    UserInvestmentProfile,
    AnalysisResult,
    CrossSellingBenefit,
)

app = FastAPI(
    title="카카오페이증권 AI 투자 어드바이저 API",
    description="하이브리드 금융 에이전트 백엔드 — Codex 플러그인 연동용",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# 요청/응답 스키마
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    user_id: str
    spending_logs: list[str]


class BenefitsRequest(BaseModel):
    matched_sectors: list[str]


class StockMatchResponse(BaseModel):
    ticker: str
    name: str
    sector: str
    weight_pct: float
    weekly_budget: list[int]
    asset_class: str


class AnalyzeResponse(BaseModel):
    user_id: str
    risk_grade: str
    risk_grade_verified: bool
    available_budget_krw: int
    matched_sectors: list[str]
    portfolio: list[StockMatchResponse]
    total_weekly_budget: list[int]


class ProfileResponse(BaseModel):
    user_id: str
    name: str
    risk_grade: str
    available_budget_krw: int
    restricted_sectors: list[str]


class BenefitResponse(BaseModel):
    sector: str
    kakao_service: str
    benefit_description: str
    coupon_code: str


# ---------------------------------------------------------------------------
# 엔드포인트
# ---------------------------------------------------------------------------

@app.get("/health")
def health_check():
    """서버 상태 확인"""
    return {"status": "ok", "service": "kakaopayscurities-advisor"}


@app.get("/user/{user_id}/profile", response_model=ProfileResponse)
def user_profile(user_id: str):
    """
    plugin.json: get_user_investment_profile 도구와 매핑
    유저의 투자 성향 등급 및 가용 예산 반환
    """
    try:
        profile = get_user_investment_profile(user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return ProfileResponse(
        user_id=profile.user_id,
        name=profile.name,
        risk_grade=profile.risk_grade,
        available_budget_krw=profile.available_budget_krw,
        restricted_sectors=profile.restricted_sectors,
    )


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    """
    plugin.json: analyze_spending_and_match_stocks 도구와 매핑
    소비 내역 분석 + 위험 등급 Hard Filtering + 포트폴리오 연산
    """
    try:
        profile = get_user_investment_profile(req.user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    result = analyze_spending_and_match_stocks(
        spending_logs=req.spending_logs,
        risk_grade=profile.risk_grade,
        available_budget_krw=profile.available_budget_krw,
    )

    return AnalyzeResponse(
        user_id=profile.user_id,
        risk_grade=profile.risk_grade,
        risk_grade_verified=result.risk_grade_verified,
        available_budget_krw=profile.available_budget_krw,
        matched_sectors=result.matched_sectors,
        portfolio=[
            StockMatchResponse(
                ticker=s.ticker,
                name=s.name,
                sector=s.sector,
                weight_pct=s.weight_pct,
                weekly_budget=s.weekly_budget,
                asset_class=s.asset_class,
            )
            for s in result.portfolio
        ],
        total_weekly_budget=result.total_weekly_budget,
    )


@app.post("/benefits", response_model=list[BenefitResponse])
def benefits(req: BenefitsRequest):
    """
    plugin.json: get_cross_selling_benefit 도구와 매핑
    카카오 그룹사 주주 우대 혜택 반환
    """
    results = get_cross_selling_benefit(req.matched_sectors)
    return [
        BenefitResponse(
            sector=b.sector,
            kakao_service=b.kakao_service,
            benefit_description=b.benefit_description,
            coupon_code=b.coupon_code,
        )
        for b in results
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
