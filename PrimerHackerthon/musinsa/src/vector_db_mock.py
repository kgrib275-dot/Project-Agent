"""
무신사 하이브리드 핏 검색 엔진

[실데이터 연결 방법]
  1) data/musinsa_reviews.csv 또는 data/musinsa_reviews.json 파일 배치
  2) 컬럼명을 SCHEMA_COLUMNS 기준으로 맞추면 자동 로드
  3) vision_vector 컬럼 없으면 상품 특성에서 자동 추정

[vision_vector 4차원 정의]
  [0] silhouette_looseness  : 0.0(타이트/슬림)   ~ 1.0(오버핏/루즈)
  [1] thigh_room            : 0.0(타이트)         ~ 1.0(여유)
  [2] hem_crop              : 0.0(롱/브레이크없음) ~ 1.0(크롭)
  [3] waist_fit             : 0.0(루즈/밴딩)      ~ 1.0(타이트/정핏)
"""

import csv
import json
import math
import sys
from pathlib import Path
from typing import Any


# ──────────────────────────────────────────────
# 스키마 정의 — 무신사 리뷰 페이지 수집 가능 컬럼
# 실데이터 CSV/JSON의 컬럼명을 아래 키에 맞추면 자동 매핑됩니다.
# ──────────────────────────────────────────────
SCHEMA_COLUMNS: dict[str, str] = {
    # ── 상품 기본 정보 ──
    "review_id":           "string  -- 후기 고유 ID (예: MSS-REV-0001)",
    "product_id":          "string  -- 상품 고유 ID",
    "product_name":        "string  -- 상품명",
    "brand_name":          "string  -- 브랜드명",
    "gender":              "string  -- 성별 타겟 (남성/여성/공용)",
    "fit_type":            "string  -- 핏 유형 (오버핏/레귤러핏/슬림핏)",
    "category_large":      "string  -- 대카테고리 (상의/하의/아우터)",
    "category_medium":     "string  -- 중카테고리 (데님/후드티셔츠/코트 등)",
    "color":               "string  -- 색상 (블랙/화이트/인디고 등)",
    "material":            "string  -- 소재 (코튼 100% / 폴리 30%+코튼 70% 등)",
    "season":              "string  -- 계절 (봄여름/가을겨울/봄가을/사계절)",
    "style_tags":          "list    -- 스타일 태그 (캐주얼/스트릿/미니멀 등)",
    # ── 상품 판매 통계 ──
    "price":               "int     -- 판매가 (원)",
    "discount_rate":       "int     -- 할인율 (%)",
    "sales_count":         "int     -- 누적 판매량",
    "wishlist_count":      "int     -- 찜 수",
    "avg_rating":          "float   -- 상품 평균 별점",
    "total_review_count":  "int     -- 상품 총 리뷰 수",
    # ── 리뷰어 정보 ──
    "reviewer_gender":     "string  -- 후기 작성자 성별 (남성/여성)",
    "reviewer_height":     "int     -- 후기 작성자 키 (cm)",
    "reviewer_weight":     "int     -- 후기 작성자 몸무게 (kg)",
    "reviewer_age_group":  "string  -- 연령대 (10대/20대/30대/40대)",
    "reviewer_body_type":  "string  -- 체형 (마른/표준/근육형/통통)",
    "reviewer_grade":      "string  -- 리뷰어 등급 (일반/우수/프리미엄)",
    # ── 구매/사이즈 정보 ──
    "purchased_size":      "string  -- 구매 사이즈 (XS/S/M/L/XL/XXL)",
    "usual_size":          "string  -- 평소 즐겨 입는 사이즈",
    "size_recommendation": "string  -- 사이즈 추천 (작음/맞음/큼)",
    # ── 후기 상세 ──
    "review_title":        "string  -- 후기 제목",
    "review_body":         "string  -- 후기 본문 텍스트",
    "rating":              "int     -- 별점 (1~5)",
    "color_satisfaction":  "string  -- 색상 만족도 (사진과 다름/비슷함/동일)",
    "material_satisfaction": "string -- 소재 만족도 (낮음/보통/높음)",
    "like_count":          "int     -- 후기 도움됨 수",
    "not_helpful_count":   "int     -- 후기 도움 안됨 수",
    "has_photo":           "bool    -- 착용 사진 첨부 여부",
    "review_date":         "string  -- 작성일 (YYYY-MM-DD)",
    # ── 핏 벡터 ──
    "vision_vector":       "list[float] -- 4차원 핏 벡터 (CLIP/ViT 추출 시뮬레이션)",
    # ── AI 파이프라인 추출 필드 ──
    "text_embedding":      "list[float] -- 8차원 리뷰 텍스트 임베딩 (VLM 추출 시뮬레이션)",
    "correction_weight":   "float       -- Self-Correction 피드백 가중치 (0.70~1.30, 구매/반품 지표 기반)",
    "vision_source":       "string      -- vision_vector 추출 소스 식별자",
}

# vision_vector 차원 레이블 (참조용)
VECTOR_DIM_LABELS = {
    0: "silhouette_looseness (실루엣 여유도)",
    1: "thigh_room           (허벅지 장력)",
    2: "hem_crop             (밑단 브레이크)",
    3: "waist_fit            (허리 피팅)",
}

# 실데이터 파일 경로 (이 경로에 파일이 있으면 자동 로드)
_DATA_DIR = Path(__file__).parent.parent / "data"
_REAL_DATA_PATHS = [
    _DATA_DIR / "musinsa_reviews.csv",
    _DATA_DIR / "musinsa_reviews.json",
    _DATA_DIR / "musinsa_reviews.jsonl",
]


# ──────────────────────────────────────────────
# 상품별 성별 타겟 매핑 (남성/여성/공용)
# 실데이터 연결 시 product_id 기준으로 자동 매핑됩니다.
PRODUCT_GENDER: dict[str, str] = {
    "MSS-PROD-001": "남성", "MSS-PROD-002": "남성", "MSS-PROD-003": "남성",
    "MSS-PROD-004": "공용", "MSS-PROD-005": "공용", "MSS-PROD-006": "남성",
    "MSS-PROD-007": "공용", "MSS-PROD-008": "공용", "MSS-PROD-009": "공용",
    "MSS-PROD-010": "여성", "MSS-PROD-011": "공용", "MSS-PROD-012": "공용",
    "MSS-PROD-013": "공용", "MSS-PROD-014": "공용", "MSS-PROD-015": "남성",
    "MSS-PROD-016": "공용", "MSS-PROD-017": "여성", "MSS-PROD-018": "남성",
    "MSS-PROD-019": "공용", "MSS-PROD-020": "공용", "MSS-PROD-021": "남성",
    "MSS-PROD-022": "여성", "MSS-PROD-023": "공용", "MSS-PROD-024": "공용",
    "MSS-PROD-025": "남성", "MSS-PROD-026": "공용", "MSS-PROD-027": "공용",
    "MSS-PROD-028": "공용",
}

# 상품별 색상 매핑 (무신사 색상 필터 기준)
PRODUCT_COLORS: dict[str, str] = {
    "MSS-PROD-001": "인디고",      "MSS-PROD-002": "블랙",       "MSS-PROD-003": "워싱블루",
    "MSS-PROD-004": "베이지",      "MSS-PROD-005": "네이비",     "MSS-PROD-006": "올리브",
    "MSS-PROD-007": "차콜",        "MSS-PROD-008": "블랙",       "MSS-PROD-009": "아이보리",
    "MSS-PROD-010": "그레이",      "MSS-PROD-011": "블랙",       "MSS-PROD-012": "라이트워싱",
    "MSS-PROD-013": "카키",        "MSS-PROD-014": "블랙",       "MSS-PROD-015": "화이트",
    "MSS-PROD-016": "블랙",        "MSS-PROD-017": "화이트",     "MSS-PROD-018": "그레이",
    "MSS-PROD-019": "네이비",      "MSS-PROD-020": "블랙",       "MSS-PROD-021": "화이트",
    "MSS-PROD-022": "베이지",      "MSS-PROD-023": "화이트",     "MSS-PROD-024": "미디엄워싱",
    "MSS-PROD-025": "올리브",      "MSS-PROD-026": "베이지",     "MSS-PROD-027": "그레이",
    "MSS-PROD-028": "블랙",
}

# 성별별 유저 풀 (체형 범위 분리 — 무신사 실사이즈 기준)
_USER_POOL_MALE   = [(h, w) for h in [165,167,168,170,171,172,173,174,175,176,177,178,179,180,181,182,183,185]
                             for w in [58,60,62,63,65,67,68,70,72,73,75,77,78,80,82,83,85,88,90]]
_USER_POOL_FEMALE = [(h, w) for h in [150,152,153,155,156,157,158,159,160,161,162,163,164,165,166,167,168]
                             for w in [42,44,45,46,48,50,51,52,53,54,55,57,58,60,62]]
_USER_POOL_UNISEX = _USER_POOL_MALE + _USER_POOL_FEMALE


def _get_fit_type(base_vector: list[float]) -> str:
    """base_vector[0] (실루엣 여유도)로 무신사 핏 유형 분류."""
    looseness = base_vector[0]
    if looseness >= 0.75:
        return "오버핏"
    elif looseness >= 0.40:
        return "레귤러핏"
    else:
        return "슬림핏"


# 상품별 추가 메타데이터 (가격/소재/계절/스타일/판매통계)
PRODUCT_METADATA: dict[str, dict] = {
    "MSS-PROD-001": {"price": 59000,   "discount_rate": 0,  "material": "코튼 99%+폴리우레탄 1%",               "season": "사계절", "style_tags": ["캐주얼","데일리"],       "sales_count": 1240, "wishlist_count": 3820, "avg_rating": 4.6, "total_review_count": 892},
    "MSS-PROD-002": {"price": 89000,   "discount_rate": 10, "material": "코튼 98%+폴리우레탄 2%",               "season": "사계절", "style_tags": ["캐주얼","스트릿"],       "sales_count": 870,  "wishlist_count": 2340, "avg_rating": 4.4, "total_review_count": 654},
    "MSS-PROD-003": {"price": 119000,  "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["스트릿","힙합"],         "sales_count": 560,  "wishlist_count": 1890, "avg_rating": 4.5, "total_review_count": 423},
    "MSS-PROD-004": {"price": 149000,  "discount_rate": 20, "material": "코튼 98%+엘라스테인 2%",               "season": "봄여름", "style_tags": ["아메카지","클래식"],     "sales_count": 430,  "wishlist_count": 1560, "avg_rating": 4.3, "total_review_count": 312},
    "MSS-PROD-005": {"price": 49000,   "discount_rate": 0,  "material": "코튼 97%+엘라스테인 3%",               "season": "사계절", "style_tags": ["캐주얼","미니멀"],       "sales_count": 1580, "wishlist_count": 4210, "avg_rating": 4.7, "total_review_count": 1103},
    "MSS-PROD-006": {"price": 79000,   "discount_rate": 15, "material": "코튼 100%",                           "season": "봄가을", "style_tags": ["밀리터리","스트릿"],     "sales_count": 720,  "wishlist_count": 2100, "avg_rating": 4.4, "total_review_count": 538},
    "MSS-PROD-007": {"price": 69000,   "discount_rate": 0,  "material": "코튼 80%+폴리에스터 20%",              "season": "사계절", "style_tags": ["스포티","캐주얼"],       "sales_count": 940,  "wishlist_count": 2780, "avg_rating": 4.5, "total_review_count": 712},
    "MSS-PROD-008": {"price": 89000,   "discount_rate": 10, "material": "폴리에스터 100%",                     "season": "사계절", "style_tags": ["스포티","애슬레저"],     "sales_count": 1100, "wishlist_count": 3200, "avg_rating": 4.6, "total_review_count": 834},
    "MSS-PROD-009": {"price": 189000,  "discount_rate": 0,  "material": "린넨 55%+레이온 45%",                 "season": "봄여름", "style_tags": ["아방가르드","유니크"],   "sales_count": 320,  "wishlist_count": 1340, "avg_rating": 4.2, "total_review_count": 234},
    "MSS-PROD-010": {"price": 389000,  "discount_rate": 0,  "material": "폴리에스터 100%",                     "season": "사계절", "style_tags": ["모던","페미닌"],         "sales_count": 180,  "wishlist_count": 2890, "avg_rating": 4.3, "total_review_count": 142},
    "MSS-PROD-011": {"price": 55000,   "discount_rate": 0,  "material": "폴리에스터 75%+레이온 21%+폴리우레탄 4%", "season": "사계절", "style_tags": ["오피스룩","미니멀"],  "sales_count": 890,  "wishlist_count": 2340, "avg_rating": 4.5, "total_review_count": 623},
    "MSS-PROD-012": {"price": 89000,   "discount_rate": 20, "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["캐주얼","데일리"],       "sales_count": 760,  "wishlist_count": 2100, "avg_rating": 4.4, "total_review_count": 567},
    "MSS-PROD-013": {"price": 59000,   "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["밀리터리","캐주얼"],     "sales_count": 640,  "wishlist_count": 1780, "avg_rating": 4.3, "total_review_count": 456},
    "MSS-PROD-014": {"price": 45000,   "discount_rate": 0,  "material": "폴리에스터 100%",                     "season": "사계절", "style_tags": ["캐주얼","편안함"],       "sales_count": 1340, "wishlist_count": 3560, "avg_rating": 4.6, "total_review_count": 978},
    "MSS-PROD-015": {"price": 99000,   "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["캐주얼","아메카지"],     "sales_count": 680,  "wishlist_count": 2230, "avg_rating": 4.5, "total_review_count": 512},
    "MSS-PROD-016": {"price": 79000,   "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["스트릿","그래픽"],       "sales_count": 920,  "wishlist_count": 3100, "avg_rating": 4.6, "total_review_count": 723},
    "MSS-PROD-017": {"price": 19900,   "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["캐주얼","미니멀"],       "sales_count": 2100, "wishlist_count": 5600, "avg_rating": 4.7, "total_review_count": 1567},
    "MSS-PROD-018": {"price": 59000,   "discount_rate": 0,  "material": "코튼 100%",                           "season": "가을겨울","style_tags": ["스포티","캐주얼"],      "sales_count": 810,  "wishlist_count": 2450, "avg_rating": 4.5, "total_review_count": 612},
    "MSS-PROD-019": {"price": 79000,   "discount_rate": 10, "material": "코튼 82%+폴리에스터 18%",              "season": "가을겨울","style_tags": ["스포티","캐주얼"],      "sales_count": 740,  "wishlist_count": 2190, "avg_rating": 4.5, "total_review_count": 534},
    "MSS-PROD-020": {"price": 109000,  "discount_rate": 0,  "material": "코튼 80%+폴리에스터 20%",              "season": "가을겨울","style_tags": ["스포티","애슬레저"],    "sales_count": 1050, "wishlist_count": 3450, "avg_rating": 4.7, "total_review_count": 834},
    "MSS-PROD-021": {"price": 129000,  "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["클래식","아이비리그"],   "sales_count": 480,  "wishlist_count": 1780, "avg_rating": 4.4, "total_review_count": 356},
    "MSS-PROD-022": {"price": 159000,  "discount_rate": 0,  "material": "울 50%+아크릴 50%",                   "season": "봄가을", "style_tags": ["아방가르드","레이어드"], "sales_count": 290,  "wishlist_count": 2100, "avg_rating": 4.3, "total_review_count": 214},
    "MSS-PROD-023": {"price": 14900,   "discount_rate": 0,  "material": "코튼 100%",                           "season": "봄여름", "style_tags": ["캐주얼","데일리"],       "sales_count": 3200, "wishlist_count": 7800, "avg_rating": 4.8, "total_review_count": 2341},
    "MSS-PROD-024": {"price": 169000,  "discount_rate": 15, "material": "코튼 100%",                           "season": "봄가을", "style_tags": ["캐주얼","아메카지"],     "sales_count": 560,  "wishlist_count": 2340, "avg_rating": 4.5, "total_review_count": 423},
    "MSS-PROD-025": {"price": 149000,  "discount_rate": 0,  "material": "나일론 100%",                         "season": "봄가을", "style_tags": ["밀리터리","캐주얼"],     "sales_count": 640,  "wishlist_count": 2780, "avg_rating": 4.4, "total_review_count": 478},
    "MSS-PROD-026": {"price": 1890000, "discount_rate": 0,  "material": "코튼 80%+폴리에스터 20%",              "season": "봄가을", "style_tags": ["클래식","럭셔리"],       "sales_count": 120,  "wishlist_count": 4500, "avg_rating": 4.6, "total_review_count": 89},
    "MSS-PROD-027": {"price": 398000,  "discount_rate": 0,  "material": "울 80%+폴리아미드 20%",               "season": "가을겨울","style_tags": ["미니멀","모던"],        "sales_count": 340,  "wishlist_count": 3200, "avg_rating": 4.5, "total_review_count": 267},
    "MSS-PROD-028": {"price": 99000,   "discount_rate": 10, "material": "폴리에스터 100%",                     "season": "사계절", "style_tags": ["스포티","애슬레저"],     "sales_count": 890,  "wishlist_count": 2900, "avg_rating": 4.6, "total_review_count": 678},
}

# ── 리뷰 생성 헬퍼 상수 ──
_SIZE_ORDER = ["XS", "S", "M", "L", "XL", "XXL"]

_REVIEW_TITLES: dict[str, dict[str, list[str]]] = {
    "하의": {
        "남성": ["기장 딱 맞아요", "허벅지 여유 완벽해요", "밑단이 자연스럽게 떨어져요", "핏이 마음에 들어요", "재구매 의향 있어요"],
        "여성": ["허리 라인 예뻐요", "다리 길어보여요", "핏이 너무 예뻐요", "만족스러워요", "재구매 했어요"],
    },
    "상의": {
        "남성": ["어깨 핏이 좋아요", "소재 부드럽고 좋아요", "오버핏 느낌 딱이에요", "색감 예뻐요", "데일리로 입기 좋아요"],
        "여성": ["색감 너무 예뻐요", "입었을 때 라인 좋아요", "소재 부드러워요", "코디하기 쉬워요", "강추해요"],
    },
    "아우터": {
        "남성": ["기장감 좋아요", "레이어드하기 좋아요", "소재 고급스러워요", "활용도 높아요", "가성비 좋아요"],
        "여성": ["착용감 편해요", "코디하기 좋아요", "색감 맘에 들어요", "기장 예뻐요", "퀄리티 좋아요"],
    },
}

_COLOR_SAT  = ["동일", "동일", "동일", "비슷함", "비슷함", "사진과 다름"]
_MATERIAL_SAT = ["높음", "높음", "높음", "보통", "보통", "낮음"]
_GRADES     = ["일반", "일반", "일반", "일반", "우수", "우수", "프리미엄"]


def _get_body_type(height: int, weight: int, gender: str) -> str:
    bmi = weight / ((height / 100) ** 2)
    if gender == "여성":
        if bmi < 18.0: return "마른"
        elif bmi < 22.0: return "표준"
        else: return "통통"
    else:
        if bmi < 18.5: return "마른"
        elif bmi < 22.5: return "표준"
        elif bmi < 25.5: return "근육형"
        else: return "통통"


def _get_age_group(seed: int) -> str:
    r = seed % 10
    if r == 0: return "10대"
    elif r <= 5: return "20대"
    elif r <= 7: return "30대"
    else: return "40대"


def _get_size_recommendation(purchased_size: str, seed: int) -> tuple[str, str]:
    idx = _SIZE_ORDER.index(purchased_size) if purchased_size in _SIZE_ORDER else 2
    r = seed % 10
    if r < 7:
        return purchased_size, "맞음"
    elif r < 9:
        usual = _SIZE_ORDER[min(idx + 1, len(_SIZE_ORDER) - 1)]
        return usual, "작음"
    else:
        usual = _SIZE_ORDER[max(idx - 1, 0)]
        return usual, "큼"

def _compute_text_embedding(
    rating: int,
    size_recommendation: str,
    material_satisfaction: str,
    color_satisfaction: str,
    has_photo: bool,
    like_count: int,
    fit_type: str,
    seed: int,
) -> list[float]:
    """
    8차원 리뷰 텍스트 임베딩 시뮬레이션.

    실제 배포 시 VLM(BERT / CLIP-Text)으로 교체합니다.
    각 차원 정의:
      [0] fit_sentiment    : 핏 만족도
      [1] comfort_score    : 착용 편안함
      [2] size_accuracy    : 사이즈 정확도
      [3] material_score   : 소재 만족도
      [4] color_accuracy   : 색상 일치도
      [5] style_relevance  : 스타일 적합성
      [6] purchase_intent  : 재구매 의향
      [7] quality_signal   : 종합 품질
    """
    mat_map  = {"높음": 0.90, "보통": 0.60, "낮음": 0.25}
    col_map  = {"동일": 0.95, "비슷함": 0.65, "사진과 다름": 0.20}
    size_map = {"맞음": 0.95, "작음": 0.45, "큼": 0.40}
    fit_map  = {"오버핏": 0.85, "레귤러핏": 0.70, "슬림핏": 0.75}

    r          = rating / 5.0
    size_score = size_map.get(size_recommendation, 0.60)
    mat_score  = mat_map.get(material_satisfaction, 0.60)
    col_score  = col_map.get(color_satisfaction, 0.60)
    fit_score  = fit_map.get(fit_type, 0.70)
    photo_b    = 0.08 if has_photo else 0.0
    like_score = min(1.0, like_count / 50.0)

    # 리뷰별 결정론적 노이즈 (시뮬레이션 photo/angle 변동)
    noise = [((seed * (i + 1) * 31337) % 97) / 1000.0 for i in range(8)]

    return [
        round(min(1.0, r * 0.55 + fit_score * 0.40 + noise[0] + photo_b * 0.05), 4),
        round(min(1.0, r * 0.50 + size_score * 0.30 + photo_b + noise[1]), 4),
        round(min(1.0, size_score * 0.80 + r * 0.20 + noise[2]), 4),
        round(min(1.0, mat_score * 0.75 + r * 0.25 + noise[3]), 4),
        round(min(1.0, col_score * 0.80 + r * 0.20 + noise[4]), 4),
        round(min(1.0, fit_score * 0.60 + r * 0.40 + noise[5]), 4),
        round(min(1.0, r * 0.65 + like_score * 0.35 + noise[6]), 4),
        round(min(1.0, (r + mat_score + col_score + size_score) / 4.0 + noise[7]), 4),
    ]


def _compute_correction_weight(
    avg_rating: float,
    size_recommendation: str,
    seed: int,
) -> float:
    """
    Self-Correction 피드백 가중치 산출 (0.70 ~ 1.30).

    실제 배포 시: BigQuery 집계된 is_purchased / is_returned 지표로 산출.
    현재는 별점·사이즈 추천·시뮬레이션 반품률로 근사합니다.

    가중치가 높을수록 검색 결과 상위에 노출됩니다.
    """
    weight = 1.0
    if avg_rating >= 4.6:
        weight += 0.15
    elif avg_rating <= 4.0:
        weight -= 0.15

    if size_recommendation == "맞음":
        weight += 0.10
    else:
        weight -= 0.10

    # 시뮬레이션된 반품 이벤트 (8% 확률)
    if (seed * 97) % 100 < 8:
        weight -= 0.05

    return round(max(0.70, min(1.30, weight)), 4)


# 상품 카탈로그 (28종)
# — 벡터 자동 추정 및 사이즈 결정의 기준으로 사용
# — 실데이터 연결 후에도 이 카탈로그로 상품 메타 조회 가능
# ──────────────────────────────────────────────
PRODUCT_CATALOG: dict[str, dict[str, Any]] = {
    # ── 하의: 데님/팬츠 ──
    "MSS-PROD-001": {
        "product_name": "와이드 데님 팬츠 (인디고)", "brand_name": "무신사 스탠다드",
        "category_large": "하의", "category_medium": "데님/팬츠",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.88, 0.82, 0.55, 0.40],
        "typical_height": (170, 182), "typical_weight": (63, 78),
    },
    "MSS-PROD-002": {
        "product_name": "슬림 스트레이트 데님 (블랙)", "brand_name": "커버낫",
        "category_large": "하의", "category_medium": "데님/팬츠",
        "typical_sizes": ["S", "M", "L"],
        "base_vector": [0.28, 0.32, 0.65, 0.80],
        "typical_height": (170, 183), "typical_weight": (60, 75),
    },
    "MSS-PROD-003": {
        "product_name": "테이퍼드 데님 팬츠 (워싱)", "brand_name": "디스이즈네버댓",
        "category_large": "하의", "category_medium": "데님/팬츠",
        "typical_sizes": ["S", "M", "L"],
        "base_vector": [0.45, 0.55, 0.80, 0.70],
        "typical_height": (168, 180), "typical_weight": (60, 75),
    },
    "MSS-PROD-004": {
        "product_name": "와이드 치노 팬츠 (베이지)", "brand_name": "폴로 랄프로렌",
        "category_large": "하의", "category_medium": "치노/슬랙스",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.82, 0.78, 0.50, 0.45],
        "typical_height": (170, 183), "typical_weight": (62, 80),
    },
    "MSS-PROD-005": {
        "product_name": "슬림 치노 팬츠 (네이비)", "brand_name": "무신사 스탠다드",
        "category_large": "하의", "category_medium": "치노/슬랙스",
        "typical_sizes": ["S", "M", "L"],
        "base_vector": [0.28, 0.30, 0.72, 0.82],
        "typical_height": (168, 180), "typical_weight": (58, 73),
    },
    "MSS-PROD-006": {
        "product_name": "멀티 포켓 카고 팬츠 (올리브)", "brand_name": "얼반드레스",
        "category_large": "하의", "category_medium": "카고/밀리터리",
        "typical_sizes": ["M", "L", "XL", "XXL"],
        "base_vector": [0.75, 0.70, 0.45, 0.55],
        "typical_height": (170, 185), "typical_weight": (65, 85),
    },
    "MSS-PROD-007": {
        "product_name": "코튼 트레이닝 팬츠 (차콜)", "brand_name": "챔피온",
        "category_large": "하의", "category_medium": "트레이닝/조거",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.70, 0.65, 0.60, 0.50],
        "typical_height": (168, 182), "typical_weight": (60, 80),
    },
    "MSS-PROD-008": {
        "product_name": "테이퍼드 조거 팬츠 (블랙)", "brand_name": "나이키",
        "category_large": "하의", "category_medium": "트레이닝/조거",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.65, 0.60, 0.85, 0.75],
        "typical_height": (167, 180), "typical_weight": (58, 77),
    },
    "MSS-PROD-009": {
        "product_name": "린넨 배기 팬츠 (아이보리)", "brand_name": "아더에러",
        "category_large": "하의", "category_medium": "데님/팬츠",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.92, 0.85, 0.40, 0.28],
        "typical_height": (172, 185), "typical_weight": (65, 83),
    },
    "MSS-PROD-010": {
        "product_name": "와이드 드레이프 슬랙스 (그레이)", "brand_name": "쟈크뮈스",
        "category_large": "하의", "category_medium": "치노/슬랙스",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.80, 0.75, 0.52, 0.48],
        "typical_height": (170, 183), "typical_weight": (62, 80),
    },
    "MSS-PROD-011": {
        "product_name": "슬림 드레스 슬랙스 (블랙)", "brand_name": "무신사 스탠다드",
        "category_large": "하의", "category_medium": "치노/슬랙스",
        "typical_sizes": ["S", "M", "L"],
        "base_vector": [0.25, 0.28, 0.72, 0.84],
        "typical_height": (168, 181), "typical_weight": (58, 73),
    },
    "MSS-PROD-012": {
        "product_name": "와이드 데님 쇼츠 (라이트워싱)", "brand_name": "리바이스",
        "category_large": "하의", "category_medium": "쇼츠/반바지",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.70, 0.65, 0.95, 0.55],
        "typical_height": (168, 183), "typical_weight": (60, 80),
    },
    "MSS-PROD-013": {
        "product_name": "코튼 쇼츠 (카키)", "brand_name": "얼반드레스",
        "category_large": "하의", "category_medium": "쇼츠/반바지",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.62, 0.58, 0.93, 0.60],
        "typical_height": (167, 182), "typical_weight": (58, 78),
    },
    "MSS-PROD-014": {
        "product_name": "밴딩 와이드 팬츠 (블랙)", "brand_name": "무신사 스탠다드",
        "category_large": "하의", "category_medium": "데님/팬츠",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.85, 0.80, 0.48, 0.25],
        "typical_height": (168, 183), "typical_weight": (60, 83),
    },
    # ── 상의 ──
    "MSS-PROD-015": {
        "product_name": "오버핏 헤비 워싱 셔츠 (화이트)", "brand_name": "커버낫",
        "category_large": "상의", "category_medium": "셔츠",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.90, 0.30, 0.20, 0.35],
        "typical_height": (170, 185), "typical_weight": (63, 83),
    },
    "MSS-PROD-016": {
        "product_name": "박시 그래픽 티셔츠 (블랙)", "brand_name": "스투시",
        "category_large": "상의", "category_medium": "반팔티셔츠",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.85, 0.28, 0.25, 0.40],
        "typical_height": (168, 183), "typical_weight": (60, 80),
    },
    "MSS-PROD-017": {
        "product_name": "크롭 반팔 티셔츠 (화이트)", "brand_name": "무신사 스탠다드",
        "category_large": "상의", "category_medium": "반팔티셔츠",
        "typical_sizes": ["XS", "S", "M", "L"],
        "base_vector": [0.55, 0.32, 0.92, 0.48],
        "typical_height": (168, 182), "typical_weight": (58, 77),
    },
    "MSS-PROD-018": {
        "product_name": "오버핏 롱슬리브 티셔츠 (그레이)", "brand_name": "챔피온",
        "category_large": "상의", "category_medium": "긴팔티셔츠",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.88, 0.30, 0.18, 0.38],
        "typical_height": (170, 185), "typical_weight": (62, 82),
    },
    "MSS-PROD-019": {
        "product_name": "크루넥 스웻셔츠 (네이비)", "brand_name": "챔피온",
        "category_large": "상의", "category_medium": "맨투맨/스웻셔츠",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.75, 0.32, 0.22, 0.45],
        "typical_height": (168, 183), "typical_weight": (60, 80),
    },
    "MSS-PROD-020": {
        "product_name": "오버핏 후드 티셔츠 (블랙)", "brand_name": "나이키",
        "category_large": "상의", "category_medium": "후드티셔츠",
        "typical_sizes": ["M", "L", "XL", "XXL"],
        "base_vector": [0.92, 0.28, 0.16, 0.38],
        "typical_height": (170, 185), "typical_weight": (63, 83),
    },
    "MSS-PROD-021": {
        "product_name": "피케 폴로 반팔 셔츠 (화이트)", "brand_name": "라코스테",
        "category_large": "상의", "category_medium": "셔츠",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.50, 0.35, 0.35, 0.65],
        "typical_height": (168, 182), "typical_weight": (60, 78),
    },
    "MSS-PROD-022": {
        "product_name": "니트 베스트 (베이지)", "brand_name": "아더에러",
        "category_large": "상의", "category_medium": "니트/스웨터",
        "typical_sizes": ["S", "M", "L"],
        "base_vector": [0.60, 0.38, 0.40, 0.55],
        "typical_height": (168, 182), "typical_weight": (60, 78),
    },
    "MSS-PROD-023": {
        "product_name": "슬리브리스 탱크탑 (화이트)", "brand_name": "무신사 스탠다드",
        "category_large": "상의", "category_medium": "반팔티셔츠",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.45, 0.40, 0.52, 0.58],
        "typical_height": (167, 183), "typical_weight": (58, 80),
    },
    # ── 아우터 ──
    "MSS-PROD-024": {
        "product_name": "오버핏 데님 재킷 (미디엄 워싱)", "brand_name": "리바이스",
        "category_large": "아우터", "category_medium": "아우터/재킷",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.88, 0.35, 0.30, 0.38],
        "typical_height": (170, 185), "typical_weight": (63, 83),
    },
    "MSS-PROD-025": {
        "product_name": "MA-1 봄버 재킷 (올리브)", "brand_name": "알파인더스트리",
        "category_large": "아우터", "category_medium": "아우터/재킷",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.70, 0.38, 0.28, 0.50],
        "typical_height": (170, 183), "typical_weight": (63, 80),
    },
    "MSS-PROD-026": {
        "product_name": "오버핏 트렌치코트 (베이지)", "brand_name": "버버리",
        "category_large": "아우터", "category_medium": "아우터/코트",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.85, 0.32, 0.15, 0.35],
        "typical_height": (172, 185), "typical_weight": (63, 83),
    },
    "MSS-PROD-027": {
        "product_name": "울 블렌드 오버코트 (그레이)", "brand_name": "아더에러",
        "category_large": "아우터", "category_medium": "아우터/코트",
        "typical_sizes": ["M", "L", "XL"],
        "base_vector": [0.82, 0.35, 0.18, 0.40],
        "typical_height": (172, 185), "typical_weight": (65, 85),
    },
    "MSS-PROD-028": {
        "product_name": "나이키 집업 후드 (블랙)", "brand_name": "나이키",
        "category_large": "아우터", "category_medium": "아우터/재킷",
        "typical_sizes": ["S", "M", "L", "XL"],
        "base_vector": [0.78, 0.33, 0.22, 0.42],
        "typical_height": (168, 183), "typical_weight": (60, 80),
    },
}


# ──────────────────────────────────────────────
# 벡터 자동 추정
# 실데이터에 vision_vector가 없을 때 상품 카탈로그 + 체형으로 추정
# ──────────────────────────────────────────────
def compute_vision_vector(
    product_id: str,
    reviewer_height: int,
    reviewer_weight: int,
    base_vector: list[float] | None = None,
) -> list[float]:
    """
    vision_vector 추정 함수.

    실데이터에 vision_vector 컬럼이 있으면 그 값을 그대로 사용하고,
    없으면 이 함수로 자동 추정합니다.

    체형 편차 반영:
      - 키가 전형 범위보다 크면 밑단 브레이크([2]) 감소 (기장이 길게 느껴짐)
      - 몸무게가 많으면 허벅지 장력([1])·허리 피팅([3]) 증가
    """
    prod = PRODUCT_CATALOG.get(product_id)
    if base_vector is None:
        base_vector = prod["base_vector"] if prod else [0.6, 0.6, 0.6, 0.6]

    if prod:
        h_mid = sum(prod["typical_height"]) / 2
        w_mid = sum(prod["typical_weight"]) / 2
        h_dev = (reviewer_height - h_mid) / 15.0
        w_dev = (reviewer_weight - w_mid) / 15.0
    else:
        h_dev, w_dev = 0.0, 0.0

    deltas = [
        -0.02 * h_dev,
        +0.04 * w_dev,
        -0.04 * h_dev,
        +0.03 * w_dev,
    ]
    return [round(max(0.0, min(1.0, base_vector[i] + deltas[i])), 4) for i in range(4)]


# ──────────────────────────────────────────────
# 데이터 로더 — 실데이터 / Mock 자동 선택
# ──────────────────────────────────────────────
def _pick_size(product_id: str, height: int, weight: int) -> str:
    prod = PRODUCT_CATALOG.get(product_id, {})
    sizes = prod.get("typical_sizes", ["S", "M", "L", "XL"])
    is_overfit = prod.get("base_vector", [0.5])[0] >= 0.75
    bmi = weight / ((height / 100) ** 2)
    if is_overfit:
        idx = 0 if bmi < 19 else 1 if bmi < 21.5 else 2 if bmi < 24 else 3
    else:
        idx = 0 if bmi < 19 else 1 if bmi < 22 else 2 if bmi < 25 else 3
        if height >= 180:
            idx = min(idx + 1, len(sizes) - 1)
    return sizes[min(idx, len(sizes) - 1)]


def _generate_mock_reviews() -> list[dict[str, Any]]:
    """Mock 리뷰 5012건 생성 (상품 28 x 유저 179). 37개 필드 완전 구성."""
    templates_male = {
        "하의": [
            "허벅지 여유 충분하고 밑단이 자연스럽게 떨어져요. {s} 추천.",
            "키 {h}cm에 {s} 착용. 기장이 딱 맞았습니다.",
            "오버핏으로 입으려면 {s}. 밑위도 여유 있어 편해요.",
            "{w}kg 기준 {s} 선택. 허벅지 핏 완벽해요.",
            "허리 핏이 정확해서 벨트 없이도 잘 고정돼요.",
        ],
        "상의": [
            "오버핏으로 루즈하게 입혀요. 어좁이도 착용 가능.",
            "키 {h}cm에 {s}. 기장이 딱 맞았습니다.",
            "소매 길이 적당하고 어깨 드롭 자연스러워요.",
            "레이어드 코디로 활용하기 좋아요. {s} 정 사이즈.",
            "박시하게 떨어지고 데일리로 편하게 입기 좋아요.",
        ],
        "아우터": [
            "오버핏으로 루즈하게 입혀요. 안에 니트 레이어드 여유 충분.",
            "키 {h}cm에 {s}. 기장이 적당하게 떨어져요.",
            "어깨 드롭 자연스럽고 어좁이도 착용 가능.",
            "봄 가을 활용도 높은 아우터. {w}kg에 {s} 착용.",
            "소재 품질 좋고 형태 유지 잘 돼요.",
        ],
    }
    templates_female = {
        "하의": [
            "허리 라인 예쁘게 잡히고 다리 길어보여요. {s} 추천.",
            "키 {h}cm에 {s} 착용. 기장이 완벽해요.",
            "{w}kg 기준 {s} 선택. 밑위가 딱 맞아요.",
            "다리 라인이 예쁘게 잡혀요. 허벅지 여유도 충분.",
            "밴딩이라 편하게 입을 수 있어요. 사이즈 잘 봐요.",
        ],
        "상의": [
            "크롭 기장이라 허리라인 예쁘게 나와요. {s} 추천.",
            "키 {h}cm에 {s}. 어깨 핏 예쁘게 떨어져요.",
            "오버핏으로 루즈하게 입어요. 여성도 착용 가능.",
            "소재 부드럽고 착용감 편안해요. {s} 정 사이즈.",
            "레이어드 코디하기 좋아요. 기장도 딱 맞아요.",
        ],
        "아우터": [
            "허리 라인 잡히면서 길이감 예뻐요. {s} 착용.",
            "키 {h}cm에 {s}. 어깨 핏 자연스럽게 떨어져요.",
            "여성도 착용 가능. 안에 니트 레이어드 여유 있어요.",
            "봄 가을 데일리로 입기 좋아요. {w}kg에 {s}.",
            "색상 예쁘고 소재 고급스러워요.",
        ],
    }

    reviews = []
    rev_idx = 0

    for prod_idx, (product_id, prod) in enumerate(PRODUCT_CATALOG.items()):
        cat_large   = prod["category_large"]
        prod_gender = PRODUCT_GENDER.get(product_id, "공용")
        prod_color  = PRODUCT_COLORS.get(product_id, "블랙")
        fit_type    = _get_fit_type(prod["base_vector"])
        meta        = PRODUCT_METADATA.get(product_id, {})

        pool = _USER_POOL_MALE if prod_gender == "남성" else (
            _USER_POOL_FEMALE if prod_gender == "여성" else _USER_POOL_UNISEX
        )

        for i in range(179):
            user_idx = (prod_idx * 37 + i * 17) % len(pool)
            height, weight = pool[user_idx]

            if prod_gender == "공용":
                reviewer_gender = "남성" if i % 2 == 0 else "여성"
            else:
                reviewer_gender = prod_gender

            tmpl_src = templates_male if reviewer_gender == "남성" else templates_female
            tmpl_list = tmpl_src.get(cat_large, tmpl_src["하의"])

            size         = _pick_size(product_id, height, weight)
            vector       = compute_vision_vector(product_id, height, weight)
            body         = tmpl_list[i % len(tmpl_list)].format(h=height, w=weight, s=size)
            rating       = 5 if rev_idx % 3 == 0 else 4
            seed         = rev_idx * 7 + prod_idx * 13
            usual_size, size_rec = _get_size_recommendation(size, seed)
            age_group    = _get_age_group(seed)
            body_type    = _get_body_type(height, weight, reviewer_gender)
            title_list   = _REVIEW_TITLES.get(cat_large, _REVIEW_TITLES["상의"]).get(reviewer_gender, [])
            title        = title_list[i % len(title_list)] if title_list else "후기"

            reviews.append({
                # 상품 기본
                "review_id":           f"MSS-REV-{rev_idx + 1:04d}",
                "product_id":          product_id,
                "product_name":        prod["product_name"],
                "brand_name":          prod["brand_name"],
                "gender":              prod_gender,
                "fit_type":            fit_type,
                "category_large":      prod["category_large"],
                "category_medium":     prod["category_medium"],
                "color":               prod_color,
                "material":            meta.get("material", ""),
                "season":              meta.get("season", "사계절"),
                "style_tags":          meta.get("style_tags", []),
                # 판매 통계
                "price":               meta.get("price", 0),
                "discount_rate":       meta.get("discount_rate", 0),
                "sales_count":         meta.get("sales_count", 0),
                "wishlist_count":      meta.get("wishlist_count", 0),
                "avg_rating":          meta.get("avg_rating", 4.5),
                "total_review_count":  meta.get("total_review_count", 0),
                # 리뷰어
                "reviewer_gender":     reviewer_gender,
                "reviewer_height":     height,
                "reviewer_weight":     weight,
                "reviewer_age_group":  age_group,
                "reviewer_body_type":  body_type,
                "reviewer_grade":      _GRADES[seed % len(_GRADES)],
                # 구매/사이즈
                "purchased_size":      size,
                "usual_size":          usual_size,
                "size_recommendation": size_rec,
                # 후기 상세
                "review_title":        title,
                "review_body":         body,
                "rating":              rating,
                "color_satisfaction":  _COLOR_SAT[seed % len(_COLOR_SAT)],
                "material_satisfaction": _MATERIAL_SAT[seed % len(_MATERIAL_SAT)],
                "like_count":          (rev_idx * 3) % 47,
                "not_helpful_count":   seed % 5,
                "has_photo":           rev_idx % 2 == 0,
                "review_date":         f"2025-{(rev_idx % 12) + 1:02d}-{(rev_idx % 28) + 1:02d}",
                # 벡터 및 AI 파이프라인 추출 필드
                "vision_vector":     vector,
                "text_embedding":    _compute_text_embedding(
                    rating, size_rec, _MATERIAL_SAT[seed % len(_MATERIAL_SAT)],
                    _COLOR_SAT[seed % len(_COLOR_SAT)],
                    rev_idx % 2 == 0, (rev_idx * 3) % 47, fit_type, seed,
                ),
                "correction_weight": _compute_correction_weight(
                    meta.get("avg_rating", 4.5), size_rec, seed,
                ),
                "vision_source":     "clip_vit_simulated",
            })
            rev_idx += 1

    return reviews


def load_reviews_from_file(path: Path) -> list[dict[str, Any]]:
    """
    실데이터 파일 로더.

    CSV/JSON/JSONL 자동 감지. vision_vector 컬럼이 없으면 자동 추정.
    컬럼명은 SCHEMA_COLUMNS 키와 일치해야 합니다.
    """
    suffix = path.suffix.lower()
    raw_rows: list[dict] = []

    if suffix == ".csv":
        with open(path, encoding="utf-8-sig") as f:
            raw_rows = list(csv.DictReader(f))
    elif suffix == ".json":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
            raw_rows = data if isinstance(data, list) else data.get("reviews", [])
    elif suffix == ".jsonl":
        with open(path, encoding="utf-8") as f:
            raw_rows = [json.loads(line) for line in f if line.strip()]

    reviews: list[dict[str, Any]] = []
    for i, row in enumerate(raw_rows):
        try:
            height = int(row["reviewer_height"])
            weight = int(row["reviewer_weight"])
            product_id = str(row["product_id"])

            # vision_vector: 파일에 있으면 파싱, 없으면 자동 추정
            raw_vec = row.get("vision_vector")
            if raw_vec:
                if isinstance(raw_vec, str):
                    vector = [float(x) for x in raw_vec.strip("[]").split(",")]
                else:
                    vector = [float(x) for x in raw_vec]
            else:
                vector = compute_vision_vector(product_id, height, weight)

            prod_gender = PRODUCT_GENDER.get(product_id, str(row.get("gender", "공용")))
            prod_color  = PRODUCT_COLORS.get(product_id, str(row.get("color", "")))
            bv = PRODUCT_CATALOG[product_id]["base_vector"] if product_id in PRODUCT_CATALOG else [0.6]*4
            fit_type = str(row.get("fit_type", "")) or _get_fit_type(bv)
            meta = PRODUCT_METADATA.get(product_id, {})
            size = str(row.get("purchased_size", ""))
            seed = i * 7
            usual_size, size_rec = _get_size_recommendation(size, seed) if size in _SIZE_ORDER else (size, str(row.get("size_recommendation", "맞음")))
            reviews.append({
                "review_id":           str(row.get("review_id", f"REAL-{i:05d}")),
                "product_id":          product_id,
                "product_name":        str(row.get("product_name", "")),
                "brand_name":          str(row.get("brand_name", "")),
                "gender":              prod_gender,
                "fit_type":            fit_type,
                "category_large":      str(row.get("category_large", "")),
                "category_medium":     str(row.get("category_medium", "")),
                "color":               prod_color,
                "material":            str(row.get("material", meta.get("material", ""))),
                "season":              str(row.get("season", meta.get("season", "사계절"))),
                "style_tags":          row.get("style_tags", meta.get("style_tags", [])),
                "price":               int(row.get("price", meta.get("price", 0))),
                "discount_rate":       int(row.get("discount_rate", meta.get("discount_rate", 0))),
                "sales_count":         int(row.get("sales_count", meta.get("sales_count", 0))),
                "wishlist_count":      int(row.get("wishlist_count", meta.get("wishlist_count", 0))),
                "avg_rating":          float(row.get("avg_rating", meta.get("avg_rating", 4.5))),
                "total_review_count":  int(row.get("total_review_count", meta.get("total_review_count", 0))),
                "reviewer_gender":     str(row.get("reviewer_gender", "")),
                "reviewer_height":     height,
                "reviewer_weight":     weight,
                "reviewer_age_group":  str(row.get("reviewer_age_group", _get_age_group(seed))),
                "reviewer_body_type":  str(row.get("reviewer_body_type", _get_body_type(height, weight, str(row.get("reviewer_gender", "남성"))))),
                "reviewer_grade":      str(row.get("reviewer_grade", "일반")),
                "purchased_size":      size,
                "usual_size":          str(row.get("usual_size", usual_size)),
                "size_recommendation": str(row.get("size_recommendation", size_rec)),
                "review_title":        str(row.get("review_title", "")),
                "review_body":         str(row.get("review_body", "")),
                "rating":              int(row.get("rating", 4)),
                "color_satisfaction":  str(row.get("color_satisfaction", "동일")),
                "material_satisfaction": str(row.get("material_satisfaction", "보통")),
                "like_count":          int(row.get("like_count", 0)),
                "not_helpful_count":   int(row.get("not_helpful_count", 0)),
                "has_photo":           str(row.get("has_photo", "false")).lower() == "true",
                "review_date":         str(row.get("review_date", "")),
                "vision_vector":       vector,
            })
        except (KeyError, ValueError, TypeError) as e:
            print(f"[Loader] 행 {i} 스킵 — {e}", file=sys.stderr)

    print(f"[Loader] 실데이터 {len(reviews)}건 로드 완료: {path.name}", file=sys.stderr)
    return reviews


def _init_db() -> list[dict[str, Any]]:
    """실데이터 파일 있으면 로드, 없으면 Mock 생성."""
    for path in _REAL_DATA_PATHS:
        if path.exists():
            return load_reviews_from_file(path)
    print("[DB] 실데이터 없음 — Mock 5012건으로 초기화", file=sys.stderr)
    return _generate_mock_reviews()


# 모듈 로드 시 DB 초기화
MOCK_REVIEW_DB: list[dict[str, Any]] = _init_db()


# ──────────────────────────────────────────────
# 검색 엔진
# ──────────────────────────────────────────────
def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a ** 2 for a in vec_a))
    norm_b = math.sqrt(sum(b ** 2 for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _metadata_filter(
    db: list[dict], height: float, weight: float,
    height_tol: float, weight_tol: float,
    category_large: str | None = None,
    category_medium: str | None = None,
    gender: str | None = None,
    reviewer_gender: str | None = None,
    fit_type: str | None = None,
    sizes: list[str] | None = None,
    color: str | None = None,
    material_filter: str | None = None,
    season_filter: str | None = None,
    style_tag: str | None = None,
    price_min: int | None = None,
    price_max: int | None = None,
    rating_min: float | None = None,
    has_photo_only: bool = False,
    size_recommendation: str | None = None,
    reviewer_age_group: str | None = None,
) -> list[dict]:
    result = [
        r for r in db
        if abs(r["reviewer_height"] - height) <= height_tol
        and abs(r["reviewer_weight"] - weight) <= weight_tol
    ]
    if category_large:
        result = [r for r in result if category_large in r.get("category_large", "")]
    if category_medium:
        result = [r for r in result if category_medium in r.get("category_medium", "")]
    if gender:
        result = [r for r in result if r.get("gender") == gender or r.get("gender") == "공용"]
    if reviewer_gender:
        result = [r for r in result if r.get("reviewer_gender") == reviewer_gender]
    if fit_type:
        result = [r for r in result if r.get("fit_type") == fit_type]
    if sizes:
        result = [r for r in result if r.get("purchased_size") in sizes]
    if color:
        result = [r for r in result if color in r.get("color", "")]
    if material_filter:
        result = [r for r in result if material_filter in r.get("material", "")]
    if season_filter:
        result = [r for r in result if season_filter in r.get("season", "")]
    if style_tag:
        result = [r for r in result if style_tag in r.get("style_tags", [])]
    if price_min is not None:
        result = [r for r in result if r.get("price", 0) >= price_min]
    if price_max is not None:
        result = [r for r in result if r.get("price", 0) <= price_max]
    if rating_min is not None:
        result = [r for r in result if r.get("rating", 0) >= rating_min]
    if has_photo_only:
        result = [r for r in result if r.get("has_photo")]
    if size_recommendation:
        result = [r for r in result if r.get("size_recommendation") == size_recommendation]
    if reviewer_age_group:
        result = [r for r in result if r.get("reviewer_age_group") == reviewer_age_group]
    return result


def search_fit_reviews(
    user_height: float,
    user_weight: float,
    user_query: str,
    query_vector: list[float] | None = None,
    top_k: int = 5,
    height_tol: float = 5.0,
    weight_tol: float = 5.0,
    category_large: str | None = None,
    category_medium: str | None = None,
    gender: str | None = None,
    reviewer_gender: str | None = None,
    fit_type: str | None = None,
    sizes: list[str] | None = None,
    color: str | None = None,
    material_filter: str | None = None,
    season_filter: str | None = None,
    style_tag: str | None = None,
    price_min: int | None = None,
    price_max: int | None = None,
    rating_min: float | None = None,
    has_photo_only: bool = False,
    size_recommendation: str | None = None,
    reviewer_age_group: str | None = None,
) -> dict[str, Any]:
    """
    하이브리드 핏 검색 메인 함수 (무신사 필터 기준).

    Args:
        user_height     : 키 (cm)
        user_weight     : 몸무게 (kg)
        user_query      : 자연어 스타일 질의
        query_vector    : 4차원 임베딩 벡터 (미전달 시 자동 파싱)
        top_k           : 반환할 최대 결과 수 (상품 기준 중복 제거)
        height_tol      : 키 허용 오차 (cm), 0건 시 자동 2배 확장
        weight_tol      : 몸무게 허용 오차 (kg), 0건 시 자동 2배 확장
        category_large  : 대카테고리 (상의/하의/아우터)
        category_medium : 중카테고리 (데님/후드티셔츠 등)
        gender          : 성별 (남성/여성) — 공용 상품은 항상 포함
        reviewer_gender : 리뷰어 성별 필터 (남성/여성)
        fit_type        : 핏 유형 (오버핏/레귤러핏/슬림핏)
        sizes           : 사이즈 목록 필터 (["S","M"] 등)
        color           : 색상 키워드 필터 (블랙/화이트 등)
        rating_min      : 최소 별점 (4.0 등)
        has_photo_only  : True 시 사진 후기만
    """
    try:
        user_height = float(user_height)
        user_weight = float(user_weight)
        if user_height <= 0 or user_weight <= 0:
            raise ValueError("키 또는 몸무게는 양수여야 합니다.")
        if user_height > 250 or user_weight > 300:
            raise ValueError("비정상적인 신체 스펙 입력입니다.")
    except (TypeError, ValueError) as e:
        print(f"[Engine Error] {e}", file=sys.stderr)
        return {"error": str(e), "results": [], "fallback_used": False, "filtered_count": 0}

    if query_vector is None or len(query_vector) != 4:
        query_vector = [0.7, 0.7, 0.7, 0.7]

    _filter_kwargs = dict(
        category_large=category_large, category_medium=category_medium,
        gender=gender, reviewer_gender=reviewer_gender, fit_type=fit_type,
        sizes=sizes, color=color, material_filter=material_filter,
        season_filter=season_filter, style_tag=style_tag,
        price_min=price_min, price_max=price_max,
        rating_min=rating_min, has_photo_only=has_photo_only,
        size_recommendation=size_recommendation, reviewer_age_group=reviewer_age_group,
    )

    # 1차 메타데이터 필터 (무신사 필터 체계)
    filtered = _metadata_filter(MOCK_REVIEW_DB, user_height, user_weight, height_tol, weight_tol, **_filter_kwargs)
    fallback_used = False

    print(
        f"[Engine Info] 검색 모수 {len(filtered)}건 "
        f"(전체 {len(MOCK_REVIEW_DB)}건, 키+-{height_tol}cm / 몸무게+-{weight_tol}kg"
        + (f" / 성별:{gender}" if gender else "")
        + (f" / 핏:{fit_type}" if fit_type else "")
        + (f" / 소재:{material_filter}" if material_filter else "")
        + (f" / 계절:{season_filter}" if season_filter else "")
        + ")",
        file=sys.stderr,
    )

    # 폴백: 0건 시 체형 오차 2배 확장 (다른 필터는 유지)
    if len(filtered) == 0:
        fallback_used = True
        height_tol *= 2
        weight_tol *= 2
        filtered = _metadata_filter(MOCK_REVIEW_DB, user_height, user_weight, height_tol, weight_tol, **_filter_kwargs)
        print(f"[Engine Info] 폴백 적용 — 오차 2배 확장 후 {len(filtered)}건 확보", file=sys.stderr)

    # 2차 하이브리드 유사도 검색
    # 최종 스코어 = vision 코사인 유사도 × correction_weight (Self-Correction 반영)
    scored = sorted(
        [{**r, "similarity_score": round(
            _cosine_similarity(query_vector, r["vision_vector"]) * r.get("correction_weight", 1.0),
            4,
        )} for r in filtered],
        key=lambda x: x["similarity_score"], reverse=True,
    )

    # 상품 기준 중복 제거 후 top_k
    seen: set[str] = set()
    top_results = []
    for r in scored:
        pid = r["product_id"]
        if pid not in seen:
            seen.add(pid)
            top_results.append(r)
        if len(top_results) >= top_k:
            break

    return {
        "results": top_results,
        "fallback_used": fallback_used,
        "filtered_count": len(filtered),
        "total_db_size": len(MOCK_REVIEW_DB),
        "user_query": user_query,
        "applied_filters": {k: v for k, v in _filter_kwargs.items() if v is not None and v is not False and v != []},
    }


# ── MCP 서버 엔트리포인트 ──
if __name__ == "__main__":
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            tool, params = req.get("tool"), req.get("params", {})
            if tool == "search_fit_reviews":
                print(json.dumps(search_fit_reviews(**params), ensure_ascii=False), flush=True)
            elif tool == "db_stats":
                cats = {}
                for r in MOCK_REVIEW_DB:
                    cats[r["category_large"]] = cats.get(r["category_large"], 0) + 1
                print(json.dumps({
                    "total_reviews": len(MOCK_REVIEW_DB),
                    "total_products": len(PRODUCT_CATALOG),
                    "category_breakdown": cats,
                    "data_source": "real" if any(p.exists() for p in _REAL_DATA_PATHS) else "mock",
                }, ensure_ascii=False), flush=True)
            else:
                print(json.dumps({"error": f"Unknown tool: {tool}"}), flush=True)
        except Exception as e:
            print(json.dumps({"error": str(e)}), flush=True)
