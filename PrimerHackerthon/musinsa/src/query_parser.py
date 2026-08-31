"""
자연어 스타일 질의 → vision_vector 4차원 변환기

패션 은어 및 키워드를 파싱하여 아래 4차원 벡터로 변환합니다.
  [0] silhouette_looseness : 0.0(타이트/슬림) ~ 1.0(오버핏/루즈)
  [1] thigh_room           : 0.0(타이트)       ~ 1.0(여유)
  [2] hem_crop             : 0.0(롱/없음)      ~ 1.0(크롭)
  [3] waist_fit            : 0.0(루즈/밴딩)    ~ 1.0(타이트/정핏)
"""

# 키워드 → 벡터 가중치 매핑
# (차원 인덱스, 방향: +1 증가 / -1 감소, 강도 0.0~1.0)
KEYWORD_MAP: list[tuple[list[str], int, float]] = [

    # ── 실루엣 여유도 [0] ──
    (["오버핏", "오버", "루즈", "박시", "여유있게", "크게", "넉넉", "빅", "헐렁"], 0, +0.9),
    (["슬림", "타이트", "딱", "핏", "정핏", "달라붙", "날씬"], 0, -0.9),
    (["약간 여유", "살짝 크게", "조금 루즈"], 0, +0.5),

    # ── 허벅지 장력 [1] ──
    (["허벅지 여유", "허벅지 넉넉", "허벅지 편한", "허벅지 루즈", "허벅지 넓게"], 1, +0.9),
    (["허벅지 슬림", "허벅지 타이트", "허벅지 딱"], 1, -0.9),
    (["어좁이", "하비", "여유롭게", "편하게"], 1, +0.5),

    # ── 밑단 브레이크 [2] ──
    (["크롭", "짧게", "발목위", "발목 위", "크롭하게", "짧은", "미니", "쇼츠", "반바지"], 2, +0.9),
    (["롱", "길게", "기장 길", "발목까지", "발목 아래", "브레이크", "브레이크 있게"], 2, -0.7),
    (["살짝 크롭", "약간 짧게", "발목 살짝"], 2, +0.5),

    # ── 허리 피팅 [3] ──
    (["허리 편한", "밴딩", "허리 루즈", "허리 여유", "허리 넉넉"], 3, -0.9),
    (["허리 잡히는", "허리 핏", "허리 타이트", "정핏", "허리 딱"], 3, +0.9),

    # ── 복합 은어 ──
    (["하비하게", "하비 핏"], 0, +0.4),   # 살짝 루즈
    (["드롭숄더", "어깨 드롭"], 0, +0.6),
    (["테이퍼드"], 1, +0.4),              # 허벅지 여유 + 밑단 슬림
    (["테이퍼드"], 2, +0.5),
    (["배기", "배기핏"], 0, +0.8),
    (["배기", "배기핏"], 1, +0.8),
    (["스키니"], 0, -0.9),
    (["스키니"], 1, -0.9),
]

# 차원별 기본값 (키워드 미감지 시)
DEFAULT_VECTOR = [0.65, 0.65, 0.60, 0.55]


def parse_query_to_vector(query: str) -> list[float]:
    """
    자연어 질의를 4차원 vision_vector로 변환.

    감지된 키워드별 가중치를 누적 평균하여 최종 벡터를 산출합니다.
    키워드 미감지 차원은 DEFAULT_VECTOR 값으로 채웁니다.
    """
    q = query.lower().replace(" ", "")

    # 차원별 가중치 누적
    dim_scores: dict[int, list[float]] = {i: [] for i in range(4)}

    for keywords, dim, strength in KEYWORD_MAP:
        for kw in keywords:
            if kw.replace(" ", "") in q:
                # +strength → 해당 차원 증가, -strength → 감소
                # 증가: DEFAULT + |strength| * (1 - DEFAULT)
                # 감소: DEFAULT - |strength| * DEFAULT
                base = DEFAULT_VECTOR[dim]
                if strength > 0:
                    score = base + abs(strength) * (1.0 - base)
                else:
                    score = base - abs(strength) * base
                dim_scores[dim].append(round(max(0.0, min(1.0, score)), 4))
                break  # 같은 키워드 그룹 내 중복 방지

    # 차원별 평균, 미감지 시 기본값
    result = []
    for i in range(4):
        if dim_scores[i]:
            result.append(round(sum(dim_scores[i]) / len(dim_scores[i]), 4))
        else:
            result.append(DEFAULT_VECTOR[i])

    return result


def parse_query_explain(query: str) -> dict:
    """파싱 결과 설명 반환 (디버깅/UI 표시용)."""
    vector = parse_query_to_vector(query)
    detected = []
    q = query.lower().replace(" ", "")
    for keywords, dim, strength in KEYWORD_MAP:
        for kw in keywords:
            if kw.replace(" ", "") in q:
                dim_label = ["실루엣여유도", "허벅지장력", "밑단브레이크", "허리피팅"][dim]
                detected.append({
                    "keyword": kw,
                    "dimension": dim_label,
                    "direction": "증가" if strength > 0 else "감소",
                })
                break
    return {
        "query": query,
        "detected_keywords": detected,
        "vector": vector,
        "vector_labels": {
            "silhouette_looseness": vector[0],
            "thigh_room": vector[1],
            "hem_crop": vector[2],
            "waist_fit": vector[3],
        },
    }
