"""
vector_db_mock.py
카카오페이증권 하이브리드 금융 에이전트 - 백엔드 연산 모듈

역할: LLM 할루시네이션 방지를 위해 모든 수치 연산과 필터링을 파이썬 단에서 선 처리.
      LLM(Codex)에는 연산이 완료된 정형 데이터만 컨텍스트로 전달한다.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal

# ---------------------------------------------------------------------------
# 도메인 타입 정의
# ---------------------------------------------------------------------------

RiskGrade = Literal["안정형", "안정추구형", "위험중립형", "적극투자형", "공격투자형"]


@dataclass
class UserInvestmentProfile:
    user_id: str
    name: str
    risk_grade: RiskGrade
    available_budget_krw: int          # 이번 달 가용 투자 예산 (원)
    restricted_sectors: list[str]      # 해당 등급에서 투자 금지된 산업군


@dataclass
class StockMatch:
    ticker: str
    name: str
    sector: str
    weight_pct: float                  # 포트폴리오 내 비중(%)
    weekly_budget: list[int]           # [Week1, Week2, Week3, Week4] 적립 금액(원)
    asset_class: Literal["개별주", "ETF", "리츠"]


@dataclass
class AnalysisResult:
    matched_sectors: list[str]
    portfolio: list[StockMatch]
    total_weekly_budget: list[int]     # 전체 포트폴리오 합산 주 단위 예산 배열
    risk_grade_verified: bool


@dataclass
class CrossSellingBenefit:
    sector: str
    kakao_service: str
    benefit_description: str
    coupon_code: str


# ---------------------------------------------------------------------------
# Mock 데이터베이스 - 유저 프로필
# ---------------------------------------------------------------------------

_USER_DB: dict[str, UserInvestmentProfile] = {
    "user_001": UserInvestmentProfile(
        user_id="user_001",
        name="김지수",
        risk_grade="위험중립형",
        available_budget_krw=200_000,
        restricted_sectors=["파생상품", "레버리지ETF"],
    ),
    "user_002": UserInvestmentProfile(
        user_id="user_002",
        name="이민준",
        risk_grade="공격투자형",
        available_budget_krw=500_000,
        restricted_sectors=[],
    ),
    "user_003": UserInvestmentProfile(
        user_id="user_003",
        name="박서연",
        risk_grade="안정형",
        available_budget_krw=100_000,
        restricted_sectors=["개별주", "레버리지ETF", "파생상품"],
    ),
}

# ---------------------------------------------------------------------------
# Mock 데이터베이스 - 소비 키워드 → 산업 카테고리 매핑
# ---------------------------------------------------------------------------

_KEYWORD_TO_SECTOR: dict[str, str] = {
    # 모빌리티
    "카카오T": "모빌리티",
    "카카오t": "모빌리티",
    "택시": "모빌리티",
    "대리": "모빌리티",
    "티맵": "모빌리티",
    "쏘카": "모빌리티",
    # 푸드테크
    "배달의민족": "푸드테크",
    "배민": "푸드테크",
    "쿠팡이츠": "푸드테크",
    "요기요": "푸드테크",
    "스타벅스": "푸드테크",
    "맥도날드": "푸드테크",
    # 미디어·엔터
    "넷플릭스": "미디어·엔터",
    "유튜브": "미디어·엔터",
    "카카오웹툰": "미디어·엔터",
    "멜론": "미디어·엔터",
    "왓챠": "미디어·엔터",
    # 이커머스
    "쿠팡": "이커머스",
    "11번가": "이커머스",
    "카카오쇼핑": "이커머스",
    "지마켓": "이커머스",
    # 핀테크·간편결제
    "카카오페이": "핀테크",
    "토스": "핀테크",
    "네이버페이": "핀테크",
    # 헬스케어
    "다이소": "리테일",
    "올리브영": "헬스케어",
    "GS25": "리테일",
    "CU": "리테일",
}

# ---------------------------------------------------------------------------
# Mock 데이터베이스 - 산업군 × 위험등급 → 추천 종목/ETF
# 위험등급이 낮을수록 ETF 비중을 높이고 변동성 낮은 자산을 배정한다.
# ---------------------------------------------------------------------------

_SECTOR_STOCK_MAP: dict[str, list[dict]] = {
    "모빌리티": [
        {"ticker": "035720", "name": "카카오모빌리티(예시ETF)", "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 30},
        {"ticker": "251340", "name": "KODEX 운송", "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 25},
        {"ticker": "A4567",  "name": "현대차",    "asset_class": "개별주",
         "min_risk": "위험중립형", "base_weight": 45},
    ],
    "푸드테크": [
        {"ticker": "078935", "name": "GS리테일",  "asset_class": "개별주",
         "min_risk": "위험중립형", "base_weight": 40},
        {"ticker": "139480", "name": "이마트",    "asset_class": "개별주",
         "min_risk": "위험중립형", "base_weight": 35},
        {"ticker": "TIGER음식료", "name": "TIGER 음식료&음료", "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 25},
    ],
    "미디어·엔터": [
        {"ticker": "035720", "name": "카카오",    "asset_class": "개별주",
         "min_risk": "적극투자형", "base_weight": 50},
        {"ticker": "KODEX미디어", "name": "KODEX 미디어&엔터테인먼트", "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 35},
        {"ticker": "352820", "name": "하이브",    "asset_class": "개별주",
         "min_risk": "공격투자형", "base_weight": 15},
    ],
    "이커머스": [
        {"ticker": "377300", "name": "카카오페이", "asset_class": "개별주",
         "min_risk": "위험중립형", "base_weight": 40},
        {"ticker": "TIGER이커머스", "name": "TIGER 이커머스&리테일", "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 60},
    ],
    "핀테크": [
        {"ticker": "377300", "name": "카카오페이", "asset_class": "개별주",
         "min_risk": "위험중립형", "base_weight": 50},
        {"ticker": "KODEX핀테크", "name": "KODEX 핀테크",  "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 50},
    ],
    "헬스케어": [
        {"ticker": "TIGER헬스케어", "name": "TIGER 헬스케어", "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 60},
        {"ticker": "068270", "name": "셀트리온",  "asset_class": "개별주",
         "min_risk": "적극투자형", "base_weight": 40},
    ],
    "리테일": [
        {"ticker": "KODEX소비재", "name": "KODEX 소비재",  "asset_class": "ETF",
         "min_risk": "안정형",   "base_weight": 70},
        {"ticker": "069960", "name": "현대백화점", "asset_class": "개별주",
         "min_risk": "위험중립형", "base_weight": 30},
    ],
}

# 위험 등급 순서 (낮을수록 안전)
_RISK_ORDER: list[RiskGrade] = [
    "안정형", "안정추구형", "위험중립형", "적극투자형", "공격투자형"
]

# ---------------------------------------------------------------------------
# Mock 데이터베이스 - 카카오 그룹사 크로스셀링 혜택
# ---------------------------------------------------------------------------

_CROSS_SELLING_DB: list[CrossSellingBenefit] = [
    CrossSellingBenefit("모빌리티",   "카카오T",         "카카오T 대리 10% 할인 쿠폰 (월 2회)",  "KAKAO_MOB_10"),
    CrossSellingBenefit("푸드테크",   "카카오톡 주문하기", "카카오톡 주문하기 3,000원 할인",        "KAKAO_FOOD_3K"),
    CrossSellingBenefit("미디어·엔터", "카카오웹툰",      "카카오웹툰 이용권 5개 무료 증정",        "KAKAO_WEBTOON_5"),
    CrossSellingBenefit("이커머스",    "카카오톡 쇼핑하기", "카카오쇼핑 5% 추가 적립",              "KAKAO_SHOP_5P"),
    CrossSellingBenefit("핀테크",     "카카오페이",       "카카오페이 머니 이자 0.5% 추가 우대",    "KAKAO_PAY_05"),
    CrossSellingBenefit("헬스케어",   "카카오헬스",       "건강검진 예약 10% 할인",               "KAKAO_HEALTH_10"),
    CrossSellingBenefit("리테일",     "카카오톡 선물하기", "선물하기 2,000원 쿠폰",               "KAKAO_GIFT_2K"),
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_user_investment_profile(user_id: str) -> UserInvestmentProfile:
    """
    유저의 투자 성향 등급 및 가용 예산을 반환한다.
    실제 환경에서는 MyData API → 금융투자협회 성향 조사 결과와 연동.
    """
    if user_id not in _USER_DB:
        raise ValueError(f"[vector_db_mock] 유저 '{user_id}'를 찾을 수 없습니다.")
    return _USER_DB[user_id]


def analyze_spending_and_match_stocks(
    spending_logs: list[str],
    risk_grade: RiskGrade,
    available_budget_krw: int,
) -> AnalysisResult:
    """
    1) 비정형 소비 내역 → 산업 카테고리 매핑
    2) 위험 등급 기반 Hard Filtering (투자 제한 종목 마스킹)
    3) 가중치 정규화 후 소액 분산 적립식 예산 배열 [W1, W2, W3, W4] 계산

    LLM은 이 함수의 출력값을 절대 수정하지 않고 그대로 렌더링해야 한다.
    """
    # Step 1: 소비 키워드 → 산업 카테고리 중복 제거
    matched_sectors: list[str] = []
    for log_entry in spending_logs:
        for keyword, sector in _KEYWORD_TO_SECTOR.items():
            if keyword.lower() in log_entry.lower() and sector not in matched_sectors:
                matched_sectors.append(sector)

    if not matched_sectors:
        matched_sectors = ["이커머스"]  # 매핑 실패 시 기본 카테고리

    user_risk_idx = _RISK_ORDER.index(risk_grade)

    # Step 2: 종목 수집 및 위험 등급 Hard Filtering
    raw_candidates: list[dict] = []
    for sector in matched_sectors:
        for stock in _SECTOR_STOCK_MAP.get(sector, []):
            stock_risk_idx = _RISK_ORDER.index(stock["min_risk"])
            # 유저 위험 등급이 종목 최소 요구 등급보다 낮으면 마스킹
            if user_risk_idx < stock_risk_idx:
                continue
            raw_candidates.append({**stock, "sector": sector})

    # 중복 ticker 제거 (가장 먼저 등장한 종목 우선)
    seen_tickers: set[str] = set()
    candidates: list[dict] = []
    for c in raw_candidates:
        if c["ticker"] not in seen_tickers:
            seen_tickers.add(c["ticker"])
            candidates.append(c)

    # Step 3: 가중치 정규화
    total_weight = sum(c["base_weight"] for c in candidates) or 1
    portfolio: list[StockMatch] = []

    for c in candidates:
        normalized_weight = round(c["base_weight"] / total_weight * 100, 1)
        # 주 단위 분산 적립: 예산의 비중만큼 배분 후 4주 균등 분할
        monthly_alloc = int(available_budget_krw * normalized_weight / 100)
        base_week = monthly_alloc // 4
        remainder = monthly_alloc % 4
        # 잔여 금액은 Week1에 추가 배정
        weekly_budget = [
            base_week + remainder,
            base_week,
            base_week,
            base_week,
        ]
        portfolio.append(
            StockMatch(
                ticker=c["ticker"],
                name=c["name"],
                sector=c["sector"],
                weight_pct=normalized_weight,
                weekly_budget=weekly_budget,
                asset_class=c["asset_class"],
            )
        )

    # 전체 포트폴리오 합산 주 단위 예산 배열
    total_weekly = [sum(s.weekly_budget[w] for s in portfolio) for w in range(4)]

    return AnalysisResult(
        matched_sectors=matched_sectors,
        portfolio=portfolio,
        total_weekly_budget=total_weekly,
        risk_grade_verified=True,
    )


def get_cross_selling_benefit(matched_sectors: list[str]) -> list[CrossSellingBenefit]:
    """
    매칭된 산업 카테고리에 해당하는 카카오 그룹사 주주 우대 혜택/쿠폰을 반환한다.
    """
    benefits = [b for b in _CROSS_SELLING_DB if b.sector in matched_sectors]
    return benefits
