# PAI_ProjectAgent

Proptier 사내 AI 에이전트 포트폴리오 모음. 대부분 Python + Streamlit 기반이며, 상세 아키텍처/의존관계는 [PROJECTS_OVERVIEW.md](./PROJECTS_OVERVIEW.md) 참고. **2026-08-31 기준 전 프로젝트 상세 재조사 반영.**

각 프로젝트 폴더는 자체 GitHub 저장소를 가진 **git submodule**이거나(★ 표시), 이 저장소에 직접 포함된 일반 폴더입니다. ☆ 표시는 자체 GitHub 저장소는 있지만 아직 이 루트 저장소에 submodule로 등록되지 않은 독립 프로젝트입니다.

## 법령·RAG 계열

| 프로젝트 | 설명 |
|---|---|
| ★ [LexAgent](https://github.com/kgrib275-dot/PAI_LexAgent) | 개인정보 법령 RAG 분석 (원조 프로젝트). Claude→Gemini 폴백, Qdrant 벡터DB. 최근 컬렉션 재생성 시 데이터 누적 버그 수정 + 대화형 에이전트 페이지 추가 |
| ★ [PolicyAgent](https://github.com/kgrib275-dot/PAI_PolicyAgent) | 개인정보 처리방침 점검·개선 문안 생성. LexAgent의 LLM 클라이언트/임베더 재사용 (`../LexAgent` 참조 필수). 포트 9002로 전환, IP 접근제한 해제 |
| ★ [ProptierAI](https://github.com/kgrib275-dot/PAI_pwc) | 부동산 세법(9개 세목) 분석. LexAgent 포크 + 하드코딩 세율 계산기 병행. 이름표 기반 개인별 권한 시스템 |

## 수집·모니터링 계열

| 프로젝트 | 설명 |
|---|---|
| ★ [GosiAgent](https://github.com/kgrib275-dot/PAI_GosiAgent) | 전국 지자체 고시·공고 자동 수집 (64개 사이트 크롤러). 최근 시스템 감사로 15건 버그 수정 + 워치독 상시루프 전환 |
| ★ [MarketInsight](https://github.com/kgrib275-dot/PAI_MarketInsight) | 브랜드/경쟁사 모니터링 + 정부 정책 수집. 감성분석은 아직 미구현 |
| ☆ [AiAxRadar](https://github.com/proptierShkim1/AiAxRadar) | AI 관련 뉴스 자동 수집·요약(Gemini)·Teams 리포트 레이더 (신규, 포트 4001) |
| ☆ [hana_p](https://github.com/proptierShkim1/Proptier_news) | 프롭티어 뉴스봇 — 부동산 뉴스 대시보드+PDF 카드덱+Gemini 챗봇, 실데이터 연동 완료 (신규, 포트 7000) |
| ★ [gov_kr](https://github.com/kgrib275-dot/PAI_GovKr) | 건축물대장 조회. 전국 대량수집 기능이 feature 브랜치에서 구현 완료(master 미병합) |
| [c_alarm](./c_alarm) | 대학원 입시 공지 알리미 (GosiAgent와 무관, 별개 목적) |

## 사내 운영 도구

| 프로젝트 | 설명 |
|---|---|
| ☆ [day_work_system_6 (DailyBot)](https://github.com/proptierShkim1/day_work_system_6) | 분양단지 광고 노출 상태 모니터링 + 협력사 등록 신청/승인 워크플로우 (신규, 포트 7001, hana_p와 무관) |

## ML/모델 실험

| 프로젝트 | 설명 |
|---|---|
| ★ [ModelFineLab](https://github.com/proptierShkim1/ModelFineLab) | Ollama gemma3:4b 한국어 채팅 테스트 + RAG 실험. 파인튜닝 페이지는 실행 없는 쇼케이스(수치 하드코딩) |
| [ModelTLab](./ModelTLab) | ModelFineLab의 QLoRA를 CPU 전용 환경에서 실제로 실행하도록 재구성한 실전판, EXAONE-3.5 파인튜닝 진행 이력 있음 |

## 개발 도구

| 프로젝트 | 설명 |
|---|---|
| ★ [local_sonar_test (SonarGuard)](https://github.com/kgrib275-dot/PAI_SonarGuard) | 정적 분석 대시보드. SonarQube는 로컬 PC 고정 구동. 완성 후 유지보수 없이 고정 운영 중 |

## 허브

| 프로젝트 | 설명 |
|---|---|
| ★ [AgentPortal](https://github.com/kgrib275-dot/PAI_AgentPortal) | 위 에이전트들을 한 화면에서 확인·이동하는 중앙 대시보드. 11개 에이전트 등록(신규 3개 반영), 접속 로그 기능 추가 |

## 해커톤/PoC

| 프로젝트 | 설명 |
|---|---|
| [PrimerHackerthon](./PrimerHackerthon) | kakaopaysecurities(마이데이터 에이전트) / musinsa(멀티모달 핏 매처) / myrealtrip(설계 프롬프트만 존재, 실구현 없음) |
| [pwc_poc](./pwc_poc) | 소개자료 PDF만 존재 |
| ★ [aipartner/P_01](https://github.com/proptierShkim1/AiPartner) | 이실장 — 아파트 GraphRAG 추천(FastAPI 백엔드 완성) + 로컬 LLM/LoRA 셀프튜닝 스튜디오 신규 추가 (P_02/P_03은 빈 폴더) |
| ★ [JAVA/P_01](https://github.com/kgrib275-dot/PAI_JavaBoard) | Java+React 세탁소 지도/예약 서비스 (`board`). 3-롤(고객/점주/관리자) 풀스택으로 확장, 게스트 예약 기능은 미완성 |

## 조사/실험 단계

| 프로젝트 | 설명 |
|---|---|
| [naver_marker_monitoring](./naver_marker_monitoring) | 네이버 부동산 마커 API 리버스엔지니어링 (신규, 모니터링 로직 미구현·재실행 시 IP차단 위험으로 중단 상태) |

## 기타

| 프로젝트 | 설명 |
|---|---|
| [FlightMap](./FlightMap) | React+d3-geo 플라이트맵 (별도 개인 프로젝트, 사내 에이전트와 무관). 초기 스캐폴딩 이후 정체, 프로덕션 빌드 이력 없음 |
| [qdrant](./qdrant) | Qdrant 설치 바이너리(zip) |

---

## 프로젝트별 워크플로우 (Flow)

> 각 항목은 실제 코드를 읽고 검증한 내용입니다. "참고"가 붙은 항목은 이름/설계 의도와 실제 구현이 다르거나, 명시적으로 확인이 필요한 부분입니다.

### 법령·RAG 계열

**LexAgent** (개인정보 법령 분석 에이전트)
Flow: 법령 API/PDF 자동 수집 → Sentence-Transformers 기반 임베딩 및 Qdrant 저장 → 유사도 검색(Advanced RAG) → Claude API 기반 조문 분석 → Streamlit 결과 제공

**PolicyAgent** (개인정보 처리방침 자동 점검 에이전트)
Flow: 처리방침 문서 입력 → 서비스 유형(민감정보/아동/CCTV 등) 자동 감지 → 체크리스트 동적 구성 → 기재 여부 추출(Claude) → RAG 근거 적절성 검토(Qdrant) → 개선 문안 생성 및 리포트 출력

**ProptierAI** (부동산 세법 계산 및 법령 분석 에이전트)
Flow: 61개 세법 법령 API 수집 → 토큰 기준 Dynamic Chunking(5.7만 청크) 및 Qdrant 저장 → 사용자 질의 입력 → [세율표 기반 즉시 계산] + [RAG 조문 실시간 검색] 하이브리드 추론 → Claude API 분석 → Streamlit 서비스 제공

### 수집·모니터링 계열

**GosiAgent** (전국 지자체 고시공고 수집·분석 자동화 에이전트)
Flow: 전국 64개 지자체 크롤링 및 첨부파일(HWP/PDF/DOCX) 수집 → SQLite 저장 → 텍스트/Image 추출 → Multi-LLM Fallback 분석(Claude → Gemini → Vertex AI) → 키워드 필터링 → Teams 알림 및 Streamlit 대시보드 제공
> 참고: 동시성은 `ThreadPoolExecutor`/`threading` 기반이며 `asyncio`는 사용하지 않습니다. "비동기"보다 "멀티스레드 병렬 수집"이 정확한 표현입니다.

**MarketInsight** (브랜드/경쟁사 모니터링 + 정부 정책 수집 에이전트)
Flow: 브랜드/정책 키워드 등록 → 채널별(네이버·다음·구글·커뮤니티)·기관별(국토부·LH·SH 등) 크롤링(requests+BeautifulSoup) → 노이즈/합성어 경계 필터링 → SQLite 저장 → 키워드 통계 분석 → Gemini API 기반 인사이트 리포트 생성 → Streamlit 대시보드·Teams 알림 제공
> 참고: 수집은 백그라운드 스레드 1개에서 순차 실행되며(스레드풀도 asyncio도 아님), 감성(긍정/부정) 분석은 아직 미구현 상태입니다.

**gov_kr** (건축물대장 조회 에이전트)
Flow: 시군구/읍면동/번지 입력(전국 배치 시 법정동 코드 순회) → data.go.kr 건축물대장 Open API 직접 호출(자체 페이지네이션) → XML 파싱(xmltodict) → pandas 변환 → (배치 수집) SQLite 체크포인트 저장 및 스레드별 진행 → Streamlit 표로 결과 제공
> 참고: LLM/AI 분석 요소가 없는 순수 공공 데이터 API 연동 도구입니다. 전국 대량수집 기능은 `feature/nationwide-collection` 브랜치에서 SDD 방식으로 구현 완료됐으나 아직 master에 병합되지 않았습니다.

**c_alarm** (대학원 입시 공지 알리미)
Flow: APScheduler cron 트리거 → 대학원 5곳 공지 페이지 순차 크롤링(requests+BeautifulSoup) → 날짜 필터링(오늘자) → 기존 저장분과 중복 제거 병합 → JSON 파일 저장 → Teams 웹훅 알림 → Streamlit 대시보드·배치로그 제공(키워드 필터는 대시보드 하이라이트 용도일 뿐 자동 발송 대상을 좁히지 않음)
> 참고: LLM 미사용, 크롤링은 순차 처리(스레드/비동기 아님)이며 저장소는 DB가 아닌 JSON 파일입니다. GosiAgent와는 무관한 대학원 입시 전용 알리미입니다.

**AiAxRadar** (AI 뉴스 레이더)
Flow: 스케줄러 트리거 → 22개 소스+YouTube 12채널 수집(RSS/네이버/arXiv/HackerNews/Reddit/YouTube) → 정규화·중복제거(URL해시+제목유사도)·키워드 필터 → Gemini 요약·중요도 스코어링 → SQLite 저장 → [Streamlit 대시보드 열람 / Teams Adaptive Card 발송 / Gemini 임베딩→AI Agent(함수호출 4종+벡터검색+웹검색) 그라운딩]
> 참고: 완성도 높은 활발히 개발 중인 프로젝트로, hana_p의 UI/PDF/배포 로직과 GosiAgent의 Teams 웹훅 패턴을 다수 이식했습니다.

**hana_p** (프롭티어 뉴스봇)
Flow: 키워드×채널(네이버·구글·다음·디시인사이드+네이버뉴스API·매경API) 수집 및 정책 7개 기관 수집 → SQLite(WAL) 저장 → 카테고리·점수 가공 → 화면별 렌더링(오늘의뉴스/부동산사동향/브리핑/정책뉴스) + Gemini 임베딩→sqlite-vec 색인 → Gemini 챗봇(함수도구 29개+온톨로지 그래프 쿼리)이 벡터검색 기반 응답 → PDF 카드덱은 동일 HTML을 Playwright로 렌더링해 다운로드 제공
> 참고: 실데이터로 완전히 연동되어 실서비스 수준으로 운영 중이며(자동 스케줄러+DB 자동백업/복구), 별도 독립 GitHub 저장소(`proptierShkim1/Proptier_news`)를 사용합니다.

### ML/모델 실험

**ModelFineLab** (한국어 채팅 테스트 랩)
Flow: Ollama(`gemma3:4b`) 채팅 요청 → Sentence-Transformers 임베딩 후 Qdrant 유사도 검색(법령/심결례/업로드 문서) → 검색 컨텍스트 결합 프롬프트 구성 → Ollama 스트리밍 응답 → Streamlit 채팅 UI 제공
Flow(부가): `gemma-7b-it`/`Llama-3.1-8B-Instruct` 대상 4bit(NF4) QLoRA 파인튜닝 실험 파이프라인 병행
> 참고: 검색은 단일 임베딩 유사도 + 임계값 필터링 수준으로, 리랭킹·쿼리 재작성 등 고급 RAG 기법은 구현되어 있지 않습니다.

**ModelTLab** (EXAONE-3.5-2.4B-Instruct 파인튜닝 실험)
Flow: 학습 데이터셋(JSONL) 로드 → EXAONE-3.5-2.4B bf16 로드 후 PEFT LoRA(r=8) 적용 → TRL `SFTTrainer`로 CPU 학습 → 어댑터 병합 및 동적 int8 양자화(`torch.quantization`) 캐시 저장 → Streamlit 채팅 앱에서 스트리밍 추론 제공
> 참고: `bitsandbytes`는 사용하지 않아 QLoRA가 아닌 표준 LoRA + 별도 동적 양자화입니다. 모델 후보 목록에 Qwen2.5-3B-Instruct 등도 등록되어 있으나, 실제 파인튜닝 대상은 EXAONE입니다.

### 사내 운영 도구

**day_work_system_6 / DailyBot(6F)** (단지광고상태관리)
Flow: 협력사가 등록 신청(대기중 상태) → Teams 알림 → 프롭티어가 승인 관리에서 승인/반려(재변경 가능) → 승인 시 수집 대상 전환 → `scheduler.py`가 정기 배치 수집과 watches(지정 일시 1회성 감시) 두 트랙을 병행 실행, naver_preland API로 광고 노출 상태 확인 → 결과 Teams 웹훅 통지 → 모든 액션(로그인/등록/승인/반려/계정관리)을 audit 로그에 actor+IP와 함께 자동 기록 → 대시보드 KPI/추이 확인
> 참고: LLM 미사용 순수 워크플로우/모니터링 도구입니다. 로그인+TOTP 2차인증이 필수이며, hana_p와는 완전히 무관한 별개 코드베이스입니다.

### 개발 도구

**local_sonar_test / SonarGuard** (정적 분석 대시보드)
Flow: 대상 폴더 지정 → `sonar-scanner` CLI 실행(subprocess) → SonarQube REST API로 이슈/핫스팟/품질 게이트 조회 → 스캔 상태·이력 JSON 저장 및 프로세스 제어(psutil) → 규칙명 번역 캐싱(스레드풀+Google 번역) → Streamlit 대시보드 표시

### 허브

**AgentPortal** (중앙 대시보드)
Flow: 클라이언트 IP 판별 → IP 화이트리스트 기반 접근 제어(관리자/이력열람 권한 분기) → 사내 에이전트 목록을 카드 그리드로 렌더링(로컬/배포 환경별 표시 분기) → 클릭 시 해당 에이전트로 이동 → (관리자) SSH/SFTP(paramiko)로 배포 서버 파일 업로드
> 참고: LLM·크롤링·벡터DB 없이 순수 대시보드/라우터 역할만 수행합니다.

### 해커톤/PoC

**PrimerHackerthon/kakaopaysecurities** (마이데이터 금융 에이전트)
Flow: 소비 로그 텍스트 입력 → 키워드-산업군 매핑 및 위험등급 하드 필터링(규칙 기반) → Claude API(Anthropic SDK) tool-use 루프로 정형 데이터 순차 조회 → 가드레일(SKILL.md) 기반 마이데이터 투자 리포트 생성 → 에이전트 궤적 로깅(JSONL)
> 참고: 파일명은 `vector_db_mock.py`이나 실제로는 벡터 검색이 아닌 규칙 기반 딕셔너리 매칭입니다.

**PrimerHackerthon/musinsa** (멀티모달 핏 매처)
Flow: 자연어 스타일 질의 → 키워드 매칭으로 vision_vector 파싱(1차) → 메타데이터 필터링 → 코사인 유사도 기반 정렬(2차, 하이브리드 검색) → FastAPI 결과 반환 및 인터랙션 텔레메트리 로깅
> 참고: 하이브리드(필터+유사도) 검색 자체는 실제 구현되어 있으나, 핏/리뷰 벡터는 결정론적으로 생성된 목업 값이고(실제 Vision/텍스트 임베딩 모델 호출 없음), "Self-Correction Loop"는 설계 의도로만 문서화되어 있을 뿐 텔레메트리를 반영해 가중치를 갱신하는 코드는 없습니다.

**aipartner/P_01 — 이실장** (아파트 추천 GraphRAG)
Flow(설계, `src/` 실제 구현): 실거래가 등 데이터 수집 → 단지별 프로필 텍스트화 및 Voyage 임베딩 → Neo4j 벡터 인덱스/그래프 적재 → 질의 시 Claude 기반 text2cypher + 벡터 검색 병렬 실행(ThreadPoolExecutor) → 결과 병합 후 Claude 리포트 생성
Flow(오프라인 데모 트랙, `demo/`): 규칙 기반 지역/조건 필터링 → 로컬 LLM(선택 시 Ollama 양자화 또는 HF 원본+LoRA 어댑터)로 섹션 텍스트 생성, 실패 시 규칙 기반 템플릿 폴백 → Streamlit 멀티페이지 UI(리포트생성/비교함/질문로그/튜닝)
> 참고: `src/api/main.py`에 실제 GraphRAG FastAPI 서버가 완성되어 있어 `app_demo.py`가 이 서버와도 계약을 공유합니다(Neo4j/Claude/Voyage 실호출). 오프라인 시연 시엔 `demo/mock_server.py`를 대신 띄우는 구조로, 최근 로컬 LLM(Ollama/HF)+LoRA 셀프튜닝 파이프라인(데이터셋 생성→학습→비교→평가)이 새로 추가됐습니다.

**JAVA/P_01** (세탁소 지도/예약 서비스, Gradle 프로젝트명 `board`)
Flow: 공공데이터포털 세탁업 인허가 CSV 실시간 다운로드 → 좌표 변환(TM→WGS84, proj4j) → JPA 엔티티로 DB 시딩 → React+Leaflet 지도 기반 검색(마커클러스터) → 영업시간·휴무일 반영한 시간대 템플릿 기준 예약(`SlotBookingService`, Redis 캐시) → WebSocket(STOMP, JWT 핸드셰이크)으로 실시간 알림 → 리뷰/QnA 작성 → 점주가 매장 소유권을 클레임 신청, 관리자가 승인/반려 및 계정 상태 관리
> 참고: 백엔드는 Spring Boot 3.3.2(Java 17)+Redis 캐싱(TTL 5분)이며, 고객/점주/관리자 3-롤 풀스택으로 확장되어 있습니다. 최상위 `생활_세탁업.csv`는 런타임에는 사용되지 않는 참고용 사본입니다(앱 구동 시마다 원격 데이터를 재다운로드). **게스트(비회원) 예약 기능은 계획만 있고 데이터 모델 필드 외에는 미구현 상태**입니다.

### 조사/실험 단계

**naver_marker_monitoring** (네이버 부동산 마커 API 조사)
Flow: `pre.land.naver.com`/`fin.land.naver.com` 대상 headed Chrome+CDP로 xhr/fetch 응답 캡처(`capture-network.js`/`capture-preland.js`) → 엔드포인트별 요청 파라미터·응답 스키마 수동 분석
> 참고: 모니터링/diff/알림 파이프라인은 전혀 구현되지 않은 API 조사 단계입니다. `fin.land.naver.com`은 반복 호출 시 IP 차단(403) 위험이 코드 주석에 명시되어 있어 **재실행은 사용자 확인 없이 진행하지 않습니다.**

### 기타

**FlightMap** (플라이트맵, 별도 개인 프로젝트)
Flow: world-atlas TopoJSON 정적 데이터 로드 → GeoJSON 변환 → d3-geo(Natural Earth 투영법) 지도 렌더링 → 도시 간 대원항로 좌표 계산(geoInterpolate) → requestAnimationFrame 기반 실시간 항로 애니메이션
> 참고: 완전 정적/클라이언트 전용으로, 백엔드나 외부 API 호출이 전혀 없습니다. 초기 스캐폴딩 이후 추가 커밋이 없고 프로덕션 빌드 이력도 없어 완성도는 낮은 프로토타입 단계입니다.

---

**공통 패턴**: Streamlit 멀티페이지 + IP/이름/로그인 화이트리스트 인증 + `.env` 기반 시크릿 + SSH/SFTP 원격 배포 + Teams 웹훅 알림. `data/`, `.env`, 벡터DB, 가상환경은 모두 gitignore 처리되어 있어 새 환경에서 실행하려면 각 프로젝트의 README/설정 절차를 따라야 합니다. 단, IP 접근제어의 구체적 정책(관리자 최소 보장 vs 완전 개방 등)은 프로젝트별로 최근 갈라졌으니 상세는 [PROJECTS_OVERVIEW.md](./PROJECTS_OVERVIEW.md)의 "참고사항" 절 확인.

서브모듈(★) 클론 시: `git clone --recurse-submodules <이 저장소 URL>`. ☆ 표시 프로젝트(AiAxRadar/hana_p/day_work_system_6)는 독립 저장소이나 아직 이 루트 저장소에 submodule로 등록되지 않았습니다.
