"""
무신사 멀티모달 핏 매처 — FastAPI 서버

실행:
  cd musinsa/src
  uvicorn main:app --reload --port 9500

테스트:
  http://localhost:9500/docs  (Swagger UI)
"""

import json
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from vector_db_mock import search_fit_reviews, MOCK_REVIEW_DB, PRODUCT_CATALOG, PRODUCT_GENDER, PRODUCT_COLORS
from logger import FitTelemetryLogger
from query_parser import parse_query_to_vector, parse_query_explain

app = FastAPI(
    title="무신사 멀티모달 핏 매처",
    description="체형(키/몸무게) + 자연어 스타일 질의 기반 하이브리드 핏 검색 플러그인",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://chat.openai.com", "http://localhost", "http://127.0.0.1"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_logger = FitTelemetryLogger()


# ── 요청/응답 스키마 ──

class SearchRequest(BaseModel):
    user_height: float = Field(..., description="키 (cm)", example=175)
    user_weight: float = Field(..., description="몸무게 (kg)", example=68)
    user_query: str = Field(..., description="자연어 스타일 질의", example="허벅지 여유있고 밑단은 크롭하게 입고 싶어")
    query_vector: list[float] | None = Field(None, description="4차원 임베딩 벡터 (생략 시 자동)")
    top_k: int = Field(5, description="반환할 최대 결과 수", ge=1, le=20)
    height_tol: float = Field(5.0, description="키 허용 오차 (cm)")
    weight_tol: float = Field(5.0, description="몸무게 허용 오차 (kg)")
    # ── 무신사 필터 ──
    category_large: str | None = Field(None, description="대카테고리 (상의/하의/아우터)")
    category_medium: str | None = Field(None, description="중카테고리 (데님/후드티셔츠/셔츠 등)")
    gender: str | None = Field(None, description="성별 (남성/여성) — 공용 상품은 항상 포함")
    reviewer_gender: str | None = Field(None, description="리뷰어 성별 필터 (남성/여성)")
    fit_type: str | None = Field(None, description="핏 유형 (오버핏/레귤러핏/슬림핏)")
    sizes: list[str] | None = Field(None, description="사이즈 목록 (XS/S/M/L/XL/XXL)")
    color: str | None = Field(None, description="색상 키워드 (블랙/화이트/베이지 등)")
    material_filter: str | None = Field(None, description="소재 키워드 (코튼/폴리에스터/린넨/울/나일론)")
    season_filter: str | None = Field(None, description="계절 (봄여름/가을겨울/봄가을/사계절)")
    style_tag: str | None = Field(None, description="스타일 태그 (캐주얼/스트릿/미니멀 등)")
    price_min: int | None = Field(None, description="최소 가격 (원)", ge=0)
    price_max: int | None = Field(None, description="최대 가격 (원)", ge=0)
    rating_min: float | None = Field(None, description="최소 별점 (4.0 / 4.5 등)", ge=1, le=5)
    has_photo_only: bool = Field(False, description="사진 후기만 조회")
    size_recommendation: str | None = Field(None, description="사이즈 추천 (작음/맞음/큼)")
    reviewer_age_group: str | None = Field(None, description="리뷰어 연령대 (10대/20대/30대/40대)")


class LogRequest(BaseModel):
    session_id: str = Field(..., description="세션 ID")
    user_id: str = Field(..., description="유저 ID")
    product_id: str = Field(..., description="상품 ID")
    user_query: str = Field(..., description="유저 질의 원문")
    matched_review_ids: list[str] = Field(..., description="매칭된 후기 ID 목록")
    is_purchased: int = Field(0, description="구매 여부 (0/1)", ge=0, le=1)
    is_returned: int = Field(0, description="반품 여부 (0/1)", ge=0, le=1)


# ── 엔드포인트 ──

@app.get("/", include_in_schema=False)
def root():
    return {"status": "ok", "plugin": "musinsa_multimodal_fit_matcher", "docs": "/docs"}


@app.get("/.well-known/ai-plugin.json", include_in_schema=False)
def plugin_manifest():
    """OpenAI 플러그인 매니페스트 서빙."""
    manifest_path = Path(__file__).parent / ".codex-plugin" / "plugin.json"
    if manifest_path.exists():
        with open(manifest_path, encoding="utf-8") as f:
            data = json.load(f)
        # 런타임에 localhost URL 자동 주입
        data["api"]["url"] = "http://localhost:9500/openapi.json"
        data["logo_url"] = "http://localhost:9500/logo.png"
        return JSONResponse(content=data)
    raise HTTPException(status_code=404, detail="plugin.json not found")


@app.post(
    "/search",
    summary="핏 리뷰 하이브리드 검색",
    description="1차 메타데이터 필터(키/몸무게) + 2차 코사인 유사도 벡터 검색으로 최적 후기를 반환합니다.",
)
def search(req: SearchRequest):
    # query_vector 미전달 시 자연어 질의에서 자동 파싱
    vector = req.query_vector if req.query_vector else parse_query_to_vector(req.user_query)

    result = search_fit_reviews(
        user_height=req.user_height,
        user_weight=req.user_weight,
        user_query=req.user_query,
        query_vector=vector,
        top_k=req.top_k,
        height_tol=req.height_tol,
        weight_tol=req.weight_tol,
        category_large=req.category_large,
        category_medium=req.category_medium,
        gender=req.gender,
        reviewer_gender=req.reviewer_gender,
        fit_type=req.fit_type,
        sizes=req.sizes,
        color=req.color,
        material_filter=req.material_filter,
        season_filter=req.season_filter,
        style_tag=req.style_tag,
        price_min=req.price_min,
        price_max=req.price_max,
        rating_min=req.rating_min,
        has_photo_only=req.has_photo_only,
        size_recommendation=req.size_recommendation,
        reviewer_age_group=req.reviewer_age_group,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post(
    "/log",
    summary="인터랙션 텔레메트리 로깅",
    description="추천 결과에 대한 구매/반품 지표를 JSONL 로그로 적재합니다.",
)
def log_interaction(req: LogRequest):
    ok = _logger.log_interaction(
        session_id=req.session_id,
        user_id=req.user_id,
        product_id=req.product_id,
        user_query=req.user_query,
        matched_review_ids=req.matched_review_ids,
        is_purchased=req.is_purchased,
        is_returned=req.is_returned,
    )
    if not ok:
        raise HTTPException(status_code=500, detail="로그 적재 실패")
    return {"status": "ok", "session_id": req.session_id}


@app.get(
    "/db/stats",
    summary="DB 현황 조회",
    description="현재 로드된 리뷰 DB 현황을 반환합니다.",
)
def db_stats():
    cat_breakdown: dict[str, int] = {}
    for r in MOCK_REVIEW_DB:
        key = r["category_large"]
        cat_breakdown[key] = cat_breakdown.get(key, 0) + 1

    return {
        "total_reviews": len(MOCK_REVIEW_DB),
        "total_products": len(PRODUCT_CATALOG),
        "category_breakdown": cat_breakdown,
        "data_source": "mock",
    }


@app.get(
    "/parse",
    summary="자연어 질의 파싱 확인",
    description="질의에서 감지된 키워드와 변환된 벡터를 확인합니다.",
)
def parse_query(q: str):
    return parse_query_explain(q)


@app.get("/ui", include_in_schema=False)
def test_ui():
    from fastapi.responses import HTMLResponse
    html = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>무신사 핏 매처 테스트</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, 'Apple SD Gothic Neo', sans-serif; background: #f5f5f5; }
  .header { background: #000; color: #fff; padding: 18px 32px; display: flex; align-items: center; gap: 12px; }
  .header .logo { font-size: 22px; font-weight: 900; letter-spacing: -1px; }
  .header .sub { font-size: 13px; color: #aaa; }
  .container { max-width: 980px; margin: 28px auto; padding: 0 16px; display: grid; grid-template-columns: 260px 1fr; gap: 20px; }
  @media(max-width:700px) { .container { grid-template-columns: 1fr; } }
  .card { background: #fff; border-radius: 10px; padding: 22px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.07); }
  .filter-panel { position: sticky; top: 16px; align-self: start; }
  .filter-title { font-size: 15px; font-weight: 800; margin-bottom: 16px; padding-bottom: 10px; border-bottom: 2px solid #000; }
  .filter-group { margin-bottom: 18px; }
  .filter-group label { font-size: 12px; font-weight: 700; color: #333; text-transform: uppercase; letter-spacing: .5px; margin-bottom: 8px; display: block; }
  .chip-group { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { padding: 5px 12px; border: 1px solid #ddd; border-radius: 20px; font-size: 13px; cursor: pointer; transition: all .15s; user-select: none; background: #fff; }
  .chip:hover { border-color: #000; }
  .chip.active { background: #000; color: #fff; border-color: #000; }
  .size-chip { width: 42px; text-align: center; padding: 5px 0; }
  input[type=number], textarea, select { width: 100%; padding: 10px 12px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; outline: none; transition: border .15s; font-family: inherit; }
  input[type=number]:focus, textarea:focus { border-color: #000; }
  .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .input-label { font-size: 12px; font-weight: 700; color: #333; margin-bottom: 5px; display: block; }
  .hint { font-size: 11px; color: #aaa; margin-top: 4px; }
  .btn-search { width: 100%; padding: 13px; background: #000; color: #fff; border: none; border-radius: 8px; font-size: 15px; font-weight: 700; cursor: pointer; transition: background .15s; margin-top: 6px; }
  .btn-search:hover { background: #222; }
  .btn-search:disabled { background: #bbb; cursor: default; }
  .btn-reset { width: 100%; padding: 8px; background: #fff; color: #666; border: 1px solid #ddd; border-radius: 8px; font-size: 13px; cursor: pointer; margin-top: 6px; }
  .btn-reset:hover { border-color: #999; color: #000; }
  .vector-box { background: #f8f8f8; border-radius: 8px; padding: 12px; margin-top: 10px; font-size: 13px; }
  .vector-bar { margin: 7px 0; display: flex; align-items: center; gap: 8px; }
  .vector-bar .vl { width: 110px; font-size: 12px; color: #555; flex-shrink: 0; }
  .bar-wrap { flex: 1; background: #e0e0e0; border-radius: 99px; height: 7px; }
  .bar-fill { height: 7px; background: #000; border-radius: 99px; transition: width .3s; }
  .bar-val { width: 36px; font-size: 12px; font-weight: 700; text-align: right; }
  .section-title { font-size: 16px; font-weight: 800; margin-bottom: 14px; }
  .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 14px; }
  .stat { text-align: center; background: #f8f8f8; border-radius: 8px; padding: 12px 8px; }
  .stat .num { font-size: 22px; font-weight: 800; }
  .stat .lbl { font-size: 11px; color: #888; margin-top: 2px; }
  .result-item { border: 1px solid #eee; border-radius: 10px; padding: 16px; margin-bottom: 10px; }
  .rank { font-size: 11px; color: #aaa; margin-bottom: 3px; }
  .product-name { font-size: 16px; font-weight: 700; margin-bottom: 2px; }
  .brand-row { font-size: 13px; color: #666; display: flex; align-items: center; flex-wrap: wrap; gap: 5px; margin-bottom: 8px; }
  .tag { display: inline-block; background: #f0f0f0; border-radius: 4px; padding: 2px 7px; font-size: 11px; }
  .gender-tag { background: #e8f0fe; color: #1a73e8; }
  .fit-tag { background: #fce8e6; color: #d93025; }
  .score-badge { display: inline-block; background: #000; color: #fff; font-size: 11px; padding: 3px 10px; border-radius: 99px; margin-right: 6px; }
  .photo-badge { display: inline-block; background: #34a853; color: #fff; font-size: 11px; padding: 3px 8px; border-radius: 99px; }
  .review-body { font-size: 14px; color: #444; line-height: 1.65; margin: 8px 0; border-left: 3px solid #eee; padding-left: 10px; }
  .meta-row { font-size: 12px; color: #999; display: flex; gap: 12px; flex-wrap: wrap; }
  .kw-row { margin-bottom: 8px; font-size: 13px; }
  #loading { display: none; text-align: center; color: #888; padding: 40px; }
  .applied-filters { font-size: 12px; color: #666; margin-bottom: 10px; }
  .applied-filters .af-tag { background: #e8f0fe; color: #1a73e8; border-radius: 4px; padding: 2px 7px; margin-right: 4px; font-size: 11px; }
</style>
</head>
<body>
<div class="header">
  <div class="logo">MUSINSA</div>
  <div class="sub">멀티모달 핏 매처 — AI 체형 기반 스타일 추천</div>
</div>
<div class="container">

  <!-- ── 좌: 필터 패널 ── -->
  <div class="filter-panel">
    <div class="card">
      <div class="filter-title">검색 조건</div>

      <!-- 체형 -->
      <div class="filter-group">
        <label>체형</label>
        <div class="row2">
          <div>
            <span class="input-label">키 (cm)</span>
            <input type="number" id="height" value="175" min="140" max="210">
          </div>
          <div>
            <span class="input-label">몸무게 (kg)</span>
            <input type="number" id="weight" value="68" min="40" max="130">
          </div>
        </div>
      </div>

      <!-- 스타일 질의 -->
      <div class="filter-group">
        <label>스타일 질의</label>
        <textarea id="query" rows="3" placeholder="예) 허벅지는 여유있고 밑단은 크롭하게. 어좁이라서 오버핏으로."></textarea>
        <div class="hint">오버핏 / 슬림 / 크롭 / 루즈 / 허벅지 여유 / 밴딩 / 테이퍼드 / 배기 등</div>
      </div>

      <!-- 성별 -->
      <div class="filter-group">
        <label>성별</label>
        <div class="chip-group">
          <div class="chip active" data-group="gender" data-val="">전체</div>
          <div class="chip" data-group="gender" data-val="남성">남성</div>
          <div class="chip" data-group="gender" data-val="여성">여성</div>
        </div>
      </div>

      <!-- 카테고리 -->
      <div class="filter-group">
        <label>카테고리</label>
        <div class="chip-group">
          <div class="chip active" data-group="cat" data-val="">전체</div>
          <div class="chip" data-group="cat" data-val="하의">하의</div>
          <div class="chip" data-group="cat" data-val="상의">상의</div>
          <div class="chip" data-group="cat" data-val="아우터">아우터</div>
        </div>
      </div>

      <!-- 핏 -->
      <div class="filter-group">
        <label>핏</label>
        <div class="chip-group">
          <div class="chip active" data-group="fit" data-val="">전체</div>
          <div class="chip" data-group="fit" data-val="오버핏">오버핏</div>
          <div class="chip" data-group="fit" data-val="레귤러핏">레귤러핏</div>
          <div class="chip" data-group="fit" data-val="슬림핏">슬림핏</div>
        </div>
      </div>

      <!-- 사이즈 -->
      <div class="filter-group">
        <label>사이즈 (중복 선택 가능)</label>
        <div class="chip-group">
          <div class="chip size-chip" data-group="size" data-val="XS">XS</div>
          <div class="chip size-chip" data-group="size" data-val="S">S</div>
          <div class="chip size-chip" data-group="size" data-val="M">M</div>
          <div class="chip size-chip" data-group="size" data-val="L">L</div>
          <div class="chip size-chip" data-group="size" data-val="XL">XL</div>
          <div class="chip size-chip" data-group="size" data-val="XXL">XXL</div>
        </div>
      </div>

      <!-- 색상 -->
      <div class="filter-group">
        <label>색상</label>
        <div class="chip-group">
          <div class="chip active" data-group="color" data-val="">전체</div>
          <div class="chip" data-group="color" data-val="블랙">블랙</div>
          <div class="chip" data-group="color" data-val="화이트">화이트</div>
          <div class="chip" data-group="color" data-val="그레이">그레이</div>
          <div class="chip" data-group="color" data-val="네이비">네이비</div>
          <div class="chip" data-group="color" data-val="베이지">베이지</div>
          <div class="chip" data-group="color" data-val="올리브">올리브</div>
          <div class="chip" data-group="color" data-val="카키">카키</div>
        </div>
      </div>

      <!-- 소재 -->
      <div class="filter-group">
        <label>소재</label>
        <div class="chip-group">
          <div class="chip active" data-group="material" data-val="">전체</div>
          <div class="chip" data-group="material" data-val="코튼">코튼</div>
          <div class="chip" data-group="material" data-val="폴리에스터">폴리에스터</div>
          <div class="chip" data-group="material" data-val="린넨">린넨</div>
          <div class="chip" data-group="material" data-val="울">울</div>
          <div class="chip" data-group="material" data-val="나일론">나일론</div>
        </div>
      </div>

      <!-- 계절 -->
      <div class="filter-group">
        <label>계절</label>
        <div class="chip-group">
          <div class="chip active" data-group="season" data-val="">전체</div>
          <div class="chip" data-group="season" data-val="봄여름">봄여름</div>
          <div class="chip" data-group="season" data-val="가을겨울">가을겨울</div>
          <div class="chip" data-group="season" data-val="봄가을">봄가을</div>
          <div class="chip" data-group="season" data-val="사계절">사계절</div>
        </div>
      </div>

      <!-- 가격대 -->
      <div class="filter-group">
        <label>가격대</label>
        <div class="chip-group">
          <div class="chip active" data-group="price" data-val="">전체</div>
          <div class="chip" data-group="price" data-val="0-50000">~5만원</div>
          <div class="chip" data-group="price" data-val="50000-100000">5~10만원</div>
          <div class="chip" data-group="price" data-val="100000-200000">10~20만원</div>
          <div class="chip" data-group="price" data-val="200000-99999999">20만원+</div>
        </div>
      </div>

      <!-- 사이즈 추천 -->
      <div class="filter-group">
        <label>사이즈 추천</label>
        <div class="chip-group">
          <div class="chip active" data-group="sizerec" data-val="">전체</div>
          <div class="chip" data-group="sizerec" data-val="작음">작음</div>
          <div class="chip" data-group="sizerec" data-val="맞음">맞음</div>
          <div class="chip" data-group="sizerec" data-val="큼">큼</div>
        </div>
      </div>

      <!-- 연령대 -->
      <div class="filter-group">
        <label>리뷰어 연령대</label>
        <div class="chip-group">
          <div class="chip active" data-group="age" data-val="">전체</div>
          <div class="chip" data-group="age" data-val="10대">10대</div>
          <div class="chip" data-group="age" data-val="20대">20대</div>
          <div class="chip" data-group="age" data-val="30대">30대</div>
          <div class="chip" data-group="age" data-val="40대">40대</div>
        </div>
      </div>

      <!-- 별점 -->
      <div class="filter-group">
        <label>최소 별점</label>
        <div class="chip-group">
          <div class="chip active" data-group="rating" data-val="">전체</div>
          <div class="chip" data-group="rating" data-val="4">★ 4.0+</div>
          <div class="chip" data-group="rating" data-val="5">★ 5.0</div>
        </div>
      </div>

      <!-- 사진 후기 -->
      <div class="filter-group">
        <label>후기 유형</label>
        <div class="chip-group">
          <div class="chip active" data-group="photo" data-val="">전체</div>
          <div class="chip" data-group="photo" data-val="1">사진 후기만</div>
        </div>
      </div>

      <button class="btn-search" onclick="doSearch()" id="btn">검색하기</button>
      <button class="btn-reset" onclick="resetFilters()">필터 초기화</button>
    </div>
  </div>

  <!-- ── 우: 결과 영역 ── -->
  <div>
    <div class="card" id="vector-card" style="display:none">
      <div class="section-title">질의 분석</div>
      <div id="keywords" class="kw-row"></div>
      <div class="vector-box" id="vector-display"></div>
    </div>
    <div id="loading">검색 중...</div>
    <div id="results"></div>
  </div>

</div>
<script>
const BASE = location.origin;
const selectedSizes = new Set();

// 단일 선택 chip (size 제외)
document.querySelectorAll('.chip[data-group]:not([data-group="size"])').forEach(el => {
  el.addEventListener('click', () => {
    document.querySelectorAll(`.chip[data-group="${el.dataset.group}"]`).forEach(c => c.classList.remove('active'));
    el.classList.add('active');
  });
});

// 사이즈 다중 선택
document.querySelectorAll('.chip[data-group="size"]').forEach(el => {
  el.addEventListener('click', () => {
    el.classList.toggle('active');
    if (el.classList.contains('active')) selectedSizes.add(el.dataset.val);
    else selectedSizes.delete(el.dataset.val);
  });
});

function getChipVal(group) {
  const el = document.querySelector(`.chip[data-group="${group}"].active`);
  return el ? el.dataset.val : '';
}

function resetFilters() {
  ['gender','cat','fit','color','material','season','price','sizerec','age','rating','photo'].forEach(g => {
    document.querySelectorAll(`.chip[data-group="${g}"]`).forEach(c => c.classList.remove('active'));
    const first = document.querySelector(`.chip[data-group="${g}"][data-val=""]`);
    if (first) first.classList.add('active');
  });
  document.querySelectorAll('.chip[data-group="size"]').forEach(c => c.classList.remove('active'));
  selectedSizes.clear();
  document.getElementById('query').value = '';
}

async function doSearch() {
  const h = +document.getElementById('height').value;
  const w = +document.getElementById('weight').value;
  const q = document.getElementById('query').value.trim();
  if (!q) { alert('스타일 질의를 입력해주세요.'); return; }

  const gender   = getChipVal('gender');
  const cat      = getChipVal('cat');
  const fit      = getChipVal('fit');
  const color    = getChipVal('color');
  const material = getChipVal('material');
  const season   = getChipVal('season');
  const price    = getChipVal('price');
  const sizerec  = getChipVal('sizerec');
  const age      = getChipVal('age');
  const rating   = getChipVal('rating');
  const photo    = getChipVal('photo');

  document.getElementById('btn').disabled = true;
  document.getElementById('loading').style.display = 'block';
  document.getElementById('results').innerHTML = '';
  document.getElementById('vector-card').style.display = 'none';

  try {
    const parseRes = await fetch(`${BASE}/parse?q=${encodeURIComponent(q)}`);
    const parsed = await parseRes.json();
    renderVector(parsed);

    const body = {
      user_height: h, user_weight: w, user_query: q,
      top_k: 5, height_tol: 7, weight_tol: 7,
    };
    if (gender)   body.gender = gender;
    if (cat)      body.category_large = cat;
    if (fit)      body.fit_type = fit;
    if (color)    body.color = color;
    if (material) body.material_filter = material;
    if (season)   body.season_filter = season;
    if (price) {
      const [pmin, pmax] = price.split('-').map(Number);
      body.price_min = pmin; body.price_max = pmax;
    }
    if (sizerec)  body.size_recommendation = sizerec;
    if (age)      body.reviewer_age_group = age;
    if (rating)   body.rating_min = parseFloat(rating);
    if (photo)    body.has_photo_only = true;
    if (selectedSizes.size > 0) body.sizes = [...selectedSizes];

    const res = await fetch(`${BASE}/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    renderResults(data, body);
  } catch(e) {
    document.getElementById('results').innerHTML = `<div class="card" style="color:red">오류: ${e.message}</div>`;
  } finally {
    document.getElementById('btn').disabled = false;
    document.getElementById('loading').style.display = 'none';
  }
}

function renderVector(parsed) {
  document.getElementById('vector-card').style.display = 'block';
  const kws = parsed.detected_keywords;
  document.getElementById('keywords').innerHTML = kws.length
    ? '감지 키워드: ' + kws.map(k=>`<span class="tag">${k.keyword} → ${k.dimension} ${k.direction}</span>`).join(' ')
    : '<span style="color:#aaa;font-size:13px">감지된 키워드 없음 (기본 벡터 사용)</span>';
  const v = parsed.vector_labels;
  const dims = [
    ['실루엣 여유도', v.silhouette_looseness],
    ['허벅지 장력',   v.thigh_room],
    ['밑단 브레이크', v.hem_crop],
    ['허리 피팅',     v.waist_fit],
  ];
  document.getElementById('vector-display').innerHTML = dims.map(([lbl, val]) => `
    <div class="vector-bar">
      <div class="vl">${lbl}</div>
      <div class="bar-wrap"><div class="bar-fill" style="width:${val*100}%"></div></div>
      <div class="bar-val">${val.toFixed(2)}</div>
    </div>`).join('');
}

function renderResults(data, body) {
  if (data.error) {
    document.getElementById('results').innerHTML = `<div class="card" style="color:red">${data.error}</div>`;
    return;
  }
  const items = data.results || [];
  const fallback = data.fallback_used ? ' <span style="color:#e67e22;font-size:12px">(폴백 적용)</span>' : '';

  // 적용 필터 태그
  const af = data.applied_filters || {};
  const afTags = Object.entries(af)
    .filter(([k,v]) => v !== null && v !== false && !(Array.isArray(v) && !v.length))
    .map(([k,v]) => `<span class="af-tag">${k}: ${Array.isArray(v) ? v.join(',') : v}</span>`)
    .join('');

  let html = `<div class="card">
    <div class="section-title">검색 결과</div>
    ${afTags ? `<div class="applied-filters">적용 필터: ${afTags}</div>` : ''}
    <div class="stats">
      <div class="stat"><div class="num">${items.length}</div><div class="lbl">매칭 상품${fallback}</div></div>
      <div class="stat"><div class="num">${data.filtered_count}</div><div class="lbl">1차 필터 통과</div></div>
      <div class="stat"><div class="num">${data.total_db_size}</div><div class="lbl">전체 DB</div></div>
    </div></div>`;

  if (!items.length) {
    html += `<div class="card" style="color:#888;text-align:center;padding:32px">
      매칭 결과 없음 — 필터를 완화하거나 체형 오차를 넓혀보세요.</div>`;
  }

  items.forEach((r, i) => {
    const gTag  = r.gender   ? `<span class="tag gender-tag">${r.gender}</span>` : '';
    const fTag  = r.fit_type ? `<span class="tag fit-tag">${r.fit_type}</span>` : '';
    const pBadge = r.has_photo ? `<span class="photo-badge">사진</span>` : '';
    const price  = r.price ? `${r.price.toLocaleString()}원${r.discount_rate ? ` <b style="color:#e53">-${r.discount_rate}%</b>` : ''}` : '';
    const szRec  = r.size_recommendation ? `<span class="tag" style="background:#fff3cd">${r.size_recommendation}</span>` : '';
    html += `<div class="result-item">
      <div class="rank">${i+1}위</div>
      <div class="product-name">${r.product_name}</div>
      <div class="brand-row">
        <span>${r.brand_name}</span>
        <span class="tag">${r.category_large}</span>
        <span class="tag">${r.category_medium}</span>
        ${gTag}${fTag}
        <span class="tag">${r.color || ''}</span>
        <span class="tag">${r.season || ''}</span>
      </div>
      <div style="margin:6px 0;font-size:13px;color:#555">
        ${price ? `<span style="font-weight:700">${price}</span> &nbsp;|&nbsp;` : ''}
        소재: ${r.material || '-'} &nbsp;|&nbsp;
        찜 ${(r.wishlist_count||0).toLocaleString()} &nbsp;|&nbsp;
        판매 ${(r.sales_count||0).toLocaleString()}
      </div>
      <div>
        <span class="score-badge">유사도 ${r.similarity_score}</span>
        ${pBadge}
      </div>
      <div class="review-body">
        ${r.review_title ? `<b>${r.review_title}</b><br>` : ''}"${r.review_body}"
      </div>
      <div class="meta-row">
        <span>구매 사이즈: <b>${r.purchased_size}</b></span>
        ${szRec}
        <span>${r.reviewer_gender || ''} ${r.reviewer_height}cm/${r.reviewer_weight}kg ${r.reviewer_age_group||''} ${r.reviewer_body_type||''}</span>
        <span>★${r.rating} (${r.color_satisfaction||''})</span>
        <span>소재만족: ${r.material_satisfaction||''}</span>
        <span>${r.review_date || ''}</span>
      </div>
    </div>`;
  });

  document.getElementById('results').innerHTML = html;
}

document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.ctrlKey) doSearch(); });
</script>
</body></html>"""
    return HTMLResponse(content=html)


@app.get(
    "/db/products",
    summary="상품 카탈로그 조회",
)
def list_products(category_large: str | None = None):
    prods = list(PRODUCT_CATALOG.values())
    if category_large:
        prods = [p for p in prods if category_large in p["category_large"]]
    return {"total": len(prods), "products": prods}
