# Project Agent — 폴더별 프로젝트 정리

`Desktop/Project Agent` 하위에 있는 프로젝트들을 폴더별로 정리한 문서. 2026-08-31 기준, 13개의 조사 에이전트를 병렬로 띄워 각 프로젝트의 실제 코드·git 이력을 직접 훑어보고 재작성함(실행은 하지 않음). 이전 버전(2026-07-27)은 [git 이력](./PROJECTS_OVERVIEW.md)으로 대조 가능.

---

## 1. AgentPortal — 중앙 대시보드 (허브)

- **역할**: 사내 AI 에이전트 11개(이전 8개 → 3개 신규)를 카드형 그리드로 모아 보여주고, 포트 소켓 체크로 실행 상태를 확인한 뒤 새 탭으로 이동시키는 Streamlit 포털. `PORTAL_ENV` 환경변수로 로컬(`192.168.14.222`)/배포서버(`192.168.10.169`) 호스트를 전환.
- **스택**: Python + Streamlit(`st.navigation` 멀티페이지), `paramiko`(SSH/SFTP 배포), `python-dotenv`
- **핵심 모듈**
  - `app.py`: 진입점. 클라이언트 IP 판별 → 권한 판정(`access_control.is_admin`/`can_view_history`) → 방문 로깅(`access_log.log_visit`, 세션당 1회) → `st.navigation()` 라우팅
  - `agents_data.py`: 에이전트 정적 리스트(현재 11개)
  - `pages/포털.py`: 카드 HTML을 한 줄 f-string으로 이어붙여 CSS Grid 렌더링(멀티라인 시 Streamlit이 코드블록으로 오인식하는 이슈 회피)
  - `pages/설정.py`, `pages/버전이력.py`, **`pages/로그.py`(신규)**: 관리자용 카드 노출/순서 편집+SSH 배포, git 커밋 이력 뷰어, 접속 로그 검색/필터/페이지네이션
  - `access_control.py` / **`access_log.py`(신규)** / `visibility_config.py`
- **관리 대상 에이전트 & 포트**

  | 에이전트 | 포트 | 역할 |
  |---|---|---|
  | LexAgent | 9001 | 개인정보 법령 RAG 분석 |
  | PolicyAgent | 9002 | 개인정보 처리방침 분석 |
  | GosiAgent | 9003 | 고시 수집 및 알림 |
  | ModelTLab | 3010 | AI 모델 파인튜닝·채팅 테스트 |
  | gov_kr | 1001 | 건축물대장 조회 |
  | SonarGuard | 2001 | 코드 취약점 스캐너 |
  | ProptierAI | 9101 | 세법 관련 법안 분석 |
  | MarketInsight | 3100 | 시장 트렌드 분석 |
  | **Proptier AI News** (hana_p) | **7000** | **프롭티어 뉴스봇 (신규 등록)** |
  | **DailyBot(6F)** (day_work_system_6) | **7001** | **단지광고상태관리 (신규 등록)** |
  | **AI RADAR** (AiAxRadar) | **4001** | **AI 뉴스 레이더 (신규 등록)** |

  > `naver_marker_monitoring`은 아직 미등록.

- **권한**: `data/access_config.json` IP 화이트리스트. **정책 변경**: 이전엔 등록 IP만 접속 가능했으나, 이번 커밋(`88cca07`)에서 포털 화면 자체는 전체 개방으로 바뀌고 설정/로그는 관리자 전용, 버전이력은 이력열람 권한자 전용으로 재정리됨. 부트스트랩 모드(등록 IP 0건 시 전체 허용) 유지, 현재 관리자 1명("성환") 등록.
- **실행**: `python -m streamlit run app.py --server.address 192.168.14.222 --server.port 9000` (`.streamlit/config.toml`은 배포 전용이라 로컬 실행 시 CLI 옵션 오버라이드 필수)
- **Flow**: 브라우저 접속(9000) → 클라이언트 IP 추출 → 화이트리스트로 admin/history 권한 판정 → `st.navigation()`이 권한별 페이지 구성 → 방문을 `access_log.jsonl`에 기록 → `PORTAL_ENV`로 로컬/배포 호스트 결정 → `visibility_config.json` 기준 노출·정렬된 카드를 소켓 체크 결과와 함께 렌더링 → "이동" 클릭 시 새 탭 오픈 → (관리자) SSH/SFTP로 배포 서버 반영
- **특이사항**: `agents_data.py`의 "DailyBot(6F)" `path` 필드가 존재하지 않는 `...\DailyBot` 폴더를 가리킴(표시용 메타데이터라 기능 장애는 없음, 실제 폴더는 `day_work_system_6`). `data/access_log.jsonl`은 gitignore되어 로컬에만 존재. `.superpowers/sdd/`에 이번 기능 개발 SDD 브리핑/리뷰 흔적 있음.

---

## 2. 법령·RAG 계열 (같은 아키텍처를 공유/상속)

### LexAgent — 개인정보 법령 RAG 분석 (원조 프로젝트)
- **문제/해결**: 개인정보 처리방침·약관의 법령 위반 여부를 수동 대조하던 것을, 법령·의결서를 벡터DB에 넣고 RAG로 근거 기반 분석하도록 자동화(근거 밖 내용은 언급 금지 → 할루시네이션 방지)
- **스택**: Claude API(claude-sonnet-4-6, 실패 시 Gemini 2.5 Flash 폴백, 키 최대 8개 라운드로빈), Qdrant(로컬 파일모드), ko-sroberta-multitask 임베딩, Streamlit
- **핵심 모듈**: analyze.py, build_db.py/build_cases.py, llm_client.py, scheduler.py, **`log_utils.py`(신규)**
- **2026-07-27 대비 변경사항(8개 커밋)**
  - **성능**: `list_law_catalog()` 캐싱 누락 수정 — 매 채팅 턴·리런마다 917개 조문을 반복 스캔하던 것을 5분 TTL 캐시로 해결
  - **버그**: f-string 내 백슬래시로 인한 Python 3.10/3.11 SyntaxError 수정
  - **문서**: `ONBOARDING.md` 신규 작성(비개발자용 신규 PC 제로베이스 셋업 가이드)
  - **접근제어 재설계**: `admin_count()` 헬퍼 추가, 설정 페이지가 **관리자 최소 1명을 항상 유지**하도록 강제(부트스트랩으로 되돌아가지 않게) — PolicyAgent와 정반대 방향
  - **로그 통합**: `log_utils.py`가 파일별 락+mtime 기반 캐시로 analysis/feedback/chat/update 로그의 동시 append 시 줄 깨짐 방지
  - **중요 버그 수정(커밋 메시지 미기재, diff에서 발견)**: `qdrant_store.py`의 `recreate_collection()` — qdrant-client 로컬모드의 `delete_collection()`이 Windows에서 직전 sqlite 연결이 GC되기 전이면 "조용히" 실패해 laws 컬렉션이 재최신화될 때마다 데이터가 계속 누적(953건→18,562건까지 실제 확인)되던 버그를 `gc.collect()`+수동 `rmtree` 폴백으로 해결
  - **신규 페이지**: `에이전트_대화형.py`(문서 업로드 없는 채팅형 RAG, IP별 대화이력 저장/재개), `수집_데이터.py`(법령/의결서 카탈로그 직접 조회)
  - `analyze.py`에 메타질문 처리 강화(법령목록/건수 집계, 조문번호·심의번호 정확 조회, 벌칙조항 자동 연결)
- **부가 기능**: 관리자 전용 "RAG_실험실"(Vector RAG vs GraphRAG A/B 비교 등, 변경 없음)
- **의존 관계**: PolicyAgent가 이 프로젝트의 `llm_client.py`/embedder/`.env`를 직접 import — 반드시 같은 부모 폴더에 함께 있어야 함

### PolicyAgent — 개인정보 처리방침 자동 점검
- **역할/의존**: 처리방침 문서의 법정 기재의무 항목 누락·부족 체크리스트 점검 + 개선 문안 생성. LexAgent를 `sys.path`로 직접 참조(자체 `.env` 없이 `../LexAgent/.env` 사용)
- **핵심 로직**: `policy_analyze.py` — STEP0(서비스유형 감지)→STEP1(체크리스트)→STEP2(기재여부 추출)→STEP3(RAG 적절성 검토)→STEP4(개선 문안 생성), **`poly_lawcase.py`(신규, 455줄)**, **`poly_chat_session_store.py`(신규)**
- **포트**: 8502 → **9002로 전환**(루트 `PolicyAgent.bat`도 반영됨, 단 루트 저장소엔 아직 uncommitted)
- **2026-07-27 대비 변경사항(8개 커밋)**
  - **접근제어 완전 해제**: `is_allowed()`가 이제 무조건 `True` 반환(허용목록은 이름 표시/관리자 지정용으로만 사용) — LexAgent와 정반대 방향으로 재설계됨
  - **신규 메뉴**: 에이전트(대화형)·수집된 법령·사례
  - **버그 수정**: qdrant-client의 지원종료된 `.search()`를 `.query_points()`로 전면 교체(벡터 검색 0건 버그 해결), 마이그레이션 시 중복 payload 제거 로직 추가
  - **마이그레이션 개선**: LexAgent와 동일한 "Windows에서 컬렉션 삭제 실패→데이터 누적" 문제를, 컬렉션 재생성 대신 **scroll+배치 delete**로 초기화하는 다른 방식으로 해결. 잔여 `.lock` 파일 자동 정리 추가
- **특이사항**: LexAgent(관리자 최소 1명 보장)와 PolicyAgent(제한 완전 철폐)의 IP 접근제어 정책이 서로 다른 방향으로 갈라진 상태 — 통합 관리 시 유의

### ProptierAI — 부동산 세법 분석 (LexAgent 포크)
- **역할**: 세법(9개 세목) RAG 분석 + 하드코딩 세율표 즉시 계산의 하이브리드 서비스. 세법 61개 법령, 토큰 청킹 약 5.7만 청크(taxes 컬렉션)
- **핵심 모듈**: `tax_calculators.py`(9개 세목 세율표+근거조문 `_ref()`), `analyze.py`, `access_control.py`(이름표 기반), `tax_calc_log.py`
- **2026-07-27 대비 변경사항**: **실질적 코드 변경 없음.** `origin/master` 대비 로컬 4개 커밋(미push): 이름표 기반 권한 재설계(이미 이전에 조사 완료) + gitignore 정리(chore) + README에 권한 시스템 문서화(docs). 기능적으로는 문서화·정리만 추가됨
- **특이사항**: 사무실 공용 IP를 여러 명이 공유해 IP 기반 권한이 개인을 구분 못하던 문제를 **이름표(비밀번호 없음, session_state+URL 쿼리파라미터) 기반 개인별 권한**으로 재설계. `cases`(판례) 컬렉션 쓰기는 admin만 가능, `db_lock`으로 동시 검색과의 경합 방지. 배포: systemd `--user` 서비스, 포트 9101

---

## 3. 수집·모니터링 계열

### GosiAgent — 전국 지자체 고시·공고 자동 수집
- **역할**: 64개 사이트 사이트별 맞춤 크롤러로 고시·공고 자동 수집, 61개 사이트는 첨부파일까지 다운로드. Claude→Gemini→Vertex AI 순차 폴백으로 정보 추출
- **2026-07-27 대비 변경사항(8개 커밋, 활발한 개발)**
  1. 중복 수집 방지: 상세URL의 목록페이지 번호 파라미터 제거(같은 글이 다른 페이지 번호로 재수집되던 버그 수정)
  2. Gemini의 빈 값 처리 버그 수정(문자열 `"null"` 대신 실제 JSON null 강제)
  3. AI 분석 대상범위 선택 기능(`scope`: unanstyle unanalyzed/failed/all + 날짜범위) — 재분석·실패건만 재시도 가능
  4. **시스템 감사 기반 15건 버그 수정(8/19, 최대 규모)**: (a) Claude는 `tools`/`tool_choice`, Gemini/Vertex는 `response_schema`로 구조화 출력 강제 + `_mark_attempted_empty()`로 실패 문서 무한 재시도 방지 (b) `DOWNLOADER_REGISTRY`/`SAVE_DIR_REGISTRY` 두 병렬 딕셔너리를 `_SITE_REGISTRY`(함수,디렉토리 튜플) 하나로 통합해 불일치 버그 원천 차단 (c) 사이트별 순차 처리를 `ThreadPoolExecutor`(최대 5개 동시)로 병렬화 (d) `scripts/healthcheck.sh` 신규(프로세스 생존확인+30분 이상 지연 시 경고) (e) 크롤러 3개 및 유틸 날짜정규화 수정
  5. **워치독 방식 전환(8/27, 최신)**: 첨부파일 미리보기 팝업(`files_dialog()`, PDF/이미지/텍스트 20MB 이하는 정적 서빙 경로로 새 탭 미리보기) + 배포 계정에 crontab 권한이 없다는 것을 실제 배포 중 발견해 `healthcheck.sh` cron 등록 대신 **5분 간격 상주 루프**(`scripts/watchdog_loop.sh`)로 교체
- **특이사항**: 8/19 전수 시스템 감사 후 대규모 버그 수정, 8/27 배포 환경 제약 발견에 따른 재설계 등 실사용 피드백 기반 개선이 활발히 진행 중

### MarketInsight — 브랜드/경쟁사 모니터링 + 정부 정책 수집
- **역할**: 브랜드·경쟁사 언급(네이버·구글뉴스·다음·디시인사이드, API키 불필요) + 정부 정책(국토부·서울시·LH·SH·HF·HUG 등 7개기관) 수집, Gemini 기반 AI 인사이트
- **2026-07-27 대비 변경사항(전부 07-28 커밋, 이후 변경 없음)**
  - 정부 정책 수집도 신규 게시물과 동일하게 백그라운드 실행+실시간 진행 표시로 전환
  - 신규 게시물/정부 정책 수집 스케줄을 완전 독립 파일로 분리
  - 정부 정책 탭에 자체 수집 이력(`policy_run_logs`) 추가
  - 동향분석 페이지에 **"AI 시장 동향 요약"**(짧은 시황 요약, 리포트와 별개) 신규 추가
  - 정책 소스 분류/인과관계 단정 금지 문구를 프롬프트 3곳이 공유하는 상수로 통합
- **특이사항**: 감성(긍정/부정) 분석은 **재확인 결과 여전히 미구현**("준비중"). 관리자 메뉴는 등록 IP 없으면 부트스트랩(전체 공개) — 보안 유의

### AiAxRadar (AI RADAR) — AI 뉴스 레이더 ✨신규 문서화
- **역할**: 관심 키워드 기반 AI 관련 뉴스를 매일 자동 수집·중복제거·요약(Gemini)하고 대시보드+Teams 아침 리포트로 제공하는 정보 레이더. "에레" 페르소나 프로젝트(단, 코드베이스 내 페르소나 지정 파일은 없음)
- **스택**: Streamlit 1.56.x, SQLite(`data/ai_news.db`), Google Gemini API(`google-genai`, 멀티 키 17개 로테이션 — 요약/스코어링/임베딩/AI Agent), Playwright(PDF 카드뉴스), paramiko(SSH/SFTP 배포)
- **핵심 모듈**: `app/Home.py`(진입점+스케줄러), `run_pipeline.py`(배치), `pipeline/collectors/*`(rss/naver_news/arxiv/hackernews/reddit/youtube, 22개 소스+YouTube 12채널), `pipeline/dedup.py`/`filters.py`/`categories.py`, `pipeline/llm.py`(Gemini 요약·스코어링), `pipeline/agent_chat.py`+`app/views/agent.py`(Gemini function-calling AI Agent, 도구 4종+벡터검색+웹검색), `pipeline/notify.py`/`report.py`(Teams Adaptive Card), `pipeline/deploy.py`(SSH 배포)
- **데이터/DB**: SQLite 단일 파일(articles/keywords/run_logs/agent_chat_sessions/article_archives/access_logs 등). `data/`, `.env`, `logs/`는 gitignore
- **포트/실행방법**: 로컬 4001, `streamlit run app/Home.py`, 배치는 `python run_pipeline.py [--dry-run]`. 원격 서버(`192.168.10.169:4001`)에 상시 배포 중
- **git 상태**: **완전 독립 저장소**, 루트 repo에는 아직 submodule로 등록 안 됨(untracked). 원격 2개(`origin`→proptierShkim1/AiAxRadar, `ainews`→kgrib275-dot/AI_NEWS). working tree clean, 커밋 66개로 활발히 개발 중
- **Flow**: 스케줄러 → 수집기(RSS/네이버/arXiv/HN/Reddit/YouTube) → 정규화 → 중복제거(URL해시+제목유사도) → 키워드 필터 → Gemini 요약·스코어링 → SQLite 저장 → [대시보드 열람 / Teams 웹훅 / 벡터화→AI Agent 그라운딩]
- **특이사항/진행상태**: 완성도 높음(계획된 기능 전부 완료 체크). hana_p의 UI/PDF/배포 로직 다수 이식(같은 오렌지 테마, IP 화이트리스트 패턴), GosiAgent와 동일한 Adaptive Card 웹훅 패턴 — 사내 다른 에이전트들과 패턴 공유 확인. Facebook/X 수집은 유료 API 제약으로 범위 제외 확정

### hana_p (프롭티어 뉴스봇) ✨신규 문서화
- **역할**: 프롭티어 브랜드 부동산·프롭테크 AI 뉴스 인텔리전스 대시보드 — 뉴스 브리핑, 부동산사 동향, 정책 뉴스, PDF 카드덱, Gemini 챗봇 통합. "프니" 페르소나 프로젝트
- **스택**: Streamlit(`st.navigation`, 오렌지 커스텀 테마), SQLite+`sqlite-vec`(벡터 검색), requests+BeautifulSoup+xml.etree, **Playwright Chromium(PDF)**, **google-genai(Gemini) — 요약·챗봇·임베딩 전부 사용**, paramiko
- **핵심 모듈**: `app.py`, `collector.py`+`crawlers/`(네이버·구글·다음·디시인사이드 + 네이버뉴스API·매경API + 정책 7개 기관), `report_pdf.py`(PDF 카드덱, Playwright), `agent_chat.py`+`ontology.py`+`graph_queries.py`(Gemini 챗봇, 함수호출 도구 29개+온톨로지 그래프 쿼리 3종), `vectorizer.py`(Gemini 임베딩+sqlite-vec 색인), `db.py`(WAL+자동백업/무결성검사/복구)
- **데이터/DB — 연동 상태(중요 정정)**: **실제 라이브 데이터로 완전히 연동되어 운영 중**(이전 메모리 기록 "미연동"은 오래된 정보였음). `data/news.db`(487MB) 확인 결과 mentions 17,591건, policy_events 265건, run_logs 10,760건, 최신 수집이 오늘(2026-08-31) 자동 수행됨. 벡터 임베딩(3072차원)까지 색인되어 AI Agent 근거 검색에 실사용
- **포트/실행방법**: 로컬 IP:포트 고정(`192.168.14.222:7000`), `hana_p.bat`으로 실행
- **git 상태**: **완전히 독립된 별도 repo**(`proptierShkim1/Proptier_news`), 루트 repo `.gitmodules`엔 미등록(미문서화 서브프로젝트). 브랜치 `main`+`worktree-naver-news-api-collection`, 활발히 개발 중
- **Flow**: 키워드×채널 수집 → mentions/policy_events 저장(WAL) → 카테고리·점수 가공 → 화면 렌더링 + 동시에 임베딩해 벡터 색인 → AI Agent가 벡터검색+29개 함수도구+웹검색으로 응답 → PDF 보고서는 동일 HTML을 Playwright로 렌더링
- **특이사항/진행상태**: **PDF 카드덱 export 완성도 높음** — 표지+랭킹1~5위 카드 6페이지, SHA-256 캐시+single-flight 락, Gemini 요약 캐시무효화까지 마무리. 실서비스 수준 운영 중(자동 스케줄러, DB 손상 시 자동백업/복구, 100명+ 동시접속 대비 캐싱). 다만 2026-08-14~19 DB 손상 이력 있음(근본 원인인 인프라 fsync는 미해결, 안전망으로 대응 중)

### gov_kr — 건축물대장 조회 ✨상세분석 완료
- **역할**: 건축물대장(data.go.kr) 조회 도구. `master`는 단건 조회 Streamlit 앱, `feature/nationwide-collection` 브랜치(현재 체크아웃 상태)는 전국 단위 대량 수집 CLI 추가 중
- **핵심 모듈**: `building_ledger.py`(PublicDataReader의 페이지네이션 버그를 우회하는 자체 API 클라이언트, 기본개요/총괄표제부 등 10개 장부 유형), `collect_nationwide.py`(CLI, `--sido`), `nationwide_worker.py`(장부 유형별 안전마진까지 반복 처리), `nationwide_db.py`(SQLite 체크포인트: `collection_progress`+`daily_quota_usage`)
- **Flow(대량수집)**: 법정동 목록 로드 → (동×장부유형) 작업 항목 사전 등록 → 장부유형별 스레드가 안전마진 내에서 pending 항목 처리 → 성공 시 DB append+done, 실패 시 attempts 증가 → 재실행 시 done 항목 스킵(체크포인트 재개형)
- **진행상태**: `.superpowers/sdd/progress.md` 확인 결과 SDD 방식으로 Task 1~7 전부 "review clean" 완료. 단, **master 미병합** feature 브랜치 상태(로컬/원격 모두 push됨)
- **특이사항**: 서비스키 일일 쿼터(안전마진 9500)를 장부 유형별로 별도 추적해 동시 스레드 실행 시 한도 초과 방지. LLM/AI 분석 요소 없는 순수 공공 데이터 API 연동 도구

### c_alarm — 대학원 입시 공지 알리미 ✨상세분석 완료(용도 정정)
- **역할(정정)**: GosiAgent 축소판이 아니라 **대학원 입시 특화 알리미** — AI/SW 관련 대학원(한양대·성균관대·고려대·연세대·서강대) 입시 공지 중 "추가모집/2차/수시" 등 키워드 매칭분을 Teams로 알림
- **스택**: Streamlit(9999), requests+BeautifulSoup(lxml), APScheduler, paramiko, **JSON 파일 기반 저장(DB 없음)**. git 저장소 아님(마지막 수정 2026-06-29~07-01 이후 정체)
- **핵심 모듈**: `config.py`(대학 5곳 CSS 셀렉터 하드코딩), `crawler.py`(대학별 파싱, 실패해도 전체 중단 없음), `notice_store.py`(`data/notices.json`), `scheduler.py`(APScheduler), `notifier.py`(Teams Legacy MessageCard), `main.py`(독립 실행 가능한 구버전 CLI, Streamlit 앱과 별개 경로)
- **중요 발견**: Streamlit 앱 경로(`scheduler.py`)의 자동 Teams 전송은 **날짜(오늘자)로만 필터링하고 키워드 필터를 적용하지 않음** — 설정 페이지의 "필터링 키워드"는 대시보드 하이라이트/조회 페이지 용도로만 쓰이고 자동 전송 대상 자체를 좁히지 않음(오늘 등록된 모든 공지가 전송 대상). 반면 구버전 `main.py`는 오늘자+키워드 이중 필터 적용
- **특이사항**: 크롤러 셀렉터가 대학 사이트 구조에 강결합 — 사이트 개편 시 조용히 0건 반환 위험

---

## 4. 사내 운영 도구

### day_work_system_6 (DailyBot(6F)) — 단지광고상태관리 ✨신규 문서화
- **역할**: 네이버 프리랜드(pre.land.naver.com) 분양단지 광고 노출 상태(광고중/광고종료)를 자동 수집·모니터링하고, 협력사가 직접 광고 등록을 신청할 수 있는 사내 도구. 로그인+TOTP 2차 인증 필수. "일일아" 페르소나 프로젝트
- **스택**: Streamlit `==1.56.0`(버전 고정), SQLite(WAL), requests, pandas, paramiko, pyotp/qrcode/cryptography(TOTP+Fernet 암호화). **LLM API 없음** — 순수 자동화·모니터링 도구
- **핵심 모듈**: `app.py`, `pages/0_단지광고상태관리.py`(대시보드/조회/단지 등록·관리/스케줄관리/팀즈웹훅관리/승인 관리/QnA), `pages/6_협력사.py`(등록 신청), `pages/5_설정.py`(슈퍼관리자 전용), `auth.py`/`totp.py`/`secret_crypto.py`, **`audit.py`**(감사 로그, actor 자동 기록), `batch.py`(`run_scheduled_batch`/`run_watch_check`), `scheduler.py`(정기 배치 + **watches** 1회성 감시 두 축), `naver_preland.py`(API 클라이언트), `notifier.py`(Teams + 락 기반 안전 갱신)
- **"단지광고상태관리"/"audit·watch" 기능 재검증**: "override"라는 리터럴 키워드는 코드에 없음 — 실제로는 (1) 승인 관리에서 이미 결정된 건도 상세보기로 재변경 가능한 기능, 또는 (2) 슈퍼관리자의 TOTP 강제 해제 기능을 가리키는 것으로 추정. "watch"는 확인됨(특정 단지 1곳을 지정 일시에 1회성 확인 후 웹훅 발송). "audit"는 로그인/2차인증/계정잠금부터 단지 등록·삭제·승인·반려·계정관리까지 모든 작업을 actor+IP와 함께 자동 기록
- **데이터/DB**: SQLite(`data/dailybot.db`, WAL, 로컬/원격 독립 파일), `db.init_db()`가 시작 시 스키마 자동 생성. `data/notification.json`(웹훅/스케줄/watch 설정), 매일 DB/썸네일 백업
- **포트/실행방법**: `streamlit run app.py --server.port 7001`. `day_work_system_6.bat`은 Windows Terminal 새 창에서 `192.168.14.222:7001` 구동+Claude CLI 창 동시 실행+5초 후 브라우저 자동 오픈. **Streamlit 1.56.0 고정 이유**: 명시적 사유 문구는 없으나 로컬/원격 독립 venv 간 UI/API 동작 불일치(버전 민감 기능) 방지 목적으로 추정. 원격 배포 시 "패키지 업데이트 포함" 체크 필요
- **git 상태**: 독립 repo(`proptierShkim1/day_work_system_6`), 현재 클린 상태(master, origin과 동기화)
- **Flow**: 협력사 등록 신청(대기중 상태) → Teams 알림 → 프롭티어 승인/반려(재변경 가능) → 승인 시 수집 대상 전환 → 스케줄러가 배치 수집(정기)+watches(1회성) 병행, 결과 Teams 통지, 모든 액션 audit 기록 → 대시보드 KPI 확인
- **진행상태**: README 최종 갱신 2026-08-07. 로그인+2차인증 필수화, 5회 실패 시 계정 잠금, 100명 동시접속 대비 성능 개선(사용자별 UI상태 분리, DB 커넥션 재사용, 캐싱) 완료. 씨티플랜 조회는 아직 목업. 알려진 미해결 이슈(README 명시): 세션 쿠키 HttpOnly 불가, IP 단위 로그인 rate limit 없음, 비밀번호 복잡도 검증 없음, TOTP 최초 설정 새치기 위험
- **특이사항**: hana_p 프로젝트와는 완전히 무관한 별개 코드베이스(교차 참조 없음, 절대 혼동/공유 금지)

---

## 5. ML/모델 실험 계열

### ModelFineLab — Ollama 채팅·RAG 포트폴리오 (submodule)
- **역할**: Ollama 기반 로컬 LLM 채팅/RAG/파인튜닝 "포트폴리오" 통합 실험실. Streamlit 멀티페이지(채팅·설정·인사이트·모델테스트·파인튜닝·데이터·지식기반)
- **스택**: Ollama(`gemma3:4b` 기본 + 모델테스트 페이지에서 6종 GGUF 비교: exaone3.5/gemma3/llama3.2/phi4-mini/qwen2.5/solar:10.7b), SQLite FTS5(대화이력), Qdrant(자체 `mopin_qdrant_data`), PEFT/TRL/bitsandbytes(`google/gemma-7b-it` QLoRA 스크립트)
- **git 상태**: `.gitmodules` URL(`proptierShkim1/ModelFineLab`)과 실제 origin 일치, 단일 커밋(`092a05f Initial import`)으로 히스토리 압축 이식됨, working tree clean
- **핵심 모듈**: `chat_app.py`, `mfl_utils.py`(DB·Ollama 스트리밍·날씨/웹검색), `rag_utils.py`(Qdrant 검색·파일 업로드 임베딩·LexAgent 동기화), `finetune/train.py`(QLoRA, GPU 전제), `pages/파인튜닝.py`(**실행 없이 고정 벤치마크 수치를 보여주는 쇼케이스 페이지** — `finetune/outputs`가 실제로 비어있어 61%→72%/VRAM 52%절감 등 수치는 재현된 게 아니라 하드코딩된 발표용 예시)
- **발견된 이슈**: (1) `mfl_sidebar.py`가 더 이상 import되지 않는 죽은 코드로 남아있음 (2) **깨진 경로**: `데이터.py`/`rag_utils.py`의 `PROPAI_QDRANT`가 더는 존재하지 않는 `Desktop/PropAI`를 참조(현재는 `ProptierAI`로 개명되어 이동됨) — "데이터" 탭과 PropAI Qdrant 동기화 기능이 조용히 실패하는 상태
- **Flow**: 채팅 시 mopin/법령/심결례 컬렉션 선택 → RAG 컨텍스트 주입 → Ollama 스트리밍. 지식기반 페이지 업로드 시 청킹→임베딩→Qdrant upsert. "지식기반"의 법령/심결례는 LexAgent Qdrant를 읽기전용 동기화

### ModelTLab — EXAONE-3.5 CPU 파인튜닝 실전판
- **역할**: ModelFineLab의 QLoRA 아이디어를 **GPU 없는 이 머신(CPU-only, RAM 16GB)에서 실제로 돌리기 위해 재구성**한 버전 + HF 원본 모델 6종 채팅 랩(코드 주석에 파생 관계 명시)
- **스택**: Transformers 직접 로드(Ollama 미사용), `LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct` 기본(+gemma-3-1b-it/Llama-3.2-3B/phi-2/Qwen2.5-3B/SOLAR-10.7B 후보, SOLAR는 RAM 부족으로 항상 배제), PEFT LoRA(bitsandbytes 없이 fp32, base bf16), int8 dynamic quantization(`.pt` 캐시)
- **핵심 모듈**: `mtl_utils.py`(`MODEL_REGISTRY`, RAM 적합성 판정, 로드/캐시/양자화, 스트리밍), `finetune/config.py`(EXAONE 전용 LoRA 타깃모듈이 Llama 계열과 다름을 `named_modules()`로 직접 확인해 반영), `finetune/train.py`(`use_cpu=True`, 체크포인트 자동 저장/재개), `finetune/compare.py`(base vs LoRA 비교 리포트)
- **실제 학습 흔적 확인**: `finetune/outputs`에 `bf16_test`(8샘플 트라이얼, 19분, loss 3.895), `trial`, `propai_full`(540샘플 전체, checkpoint-10/15까지 진행)이 실제 adapter와 함께 존재 — ModelFineLab의 빈 `finetune/outputs`와 대비
- **관계**: 데이터셋(`propai_instructions.jsonl` 540건)이 ModelFineLab과 byte-identical — 같은 PropAI 부동산 도메인 학습 데이터 공유. ModelFineLab이 "쇼케이스(수치는 예시)"라면 ModelTLab은 "CPU 환경에서 실제로 실행 가능하게 재구성한 실전 버전"
- **특이사항**: 로그 파일이 CP949/EUC-KR로 UTF-8 콘솔에서 깨져 보임. `ModelTLab.bat` → `http://192.168.14.222:3010`

---

## 6. 개발 도구

### SonarGuard (`local_sonar_test`) — 정적 분석 대시보드
- **역할**: 로컬 폴더를 지정해 SonarQube(Docker 없이 standalone)로 취약점/버그/코드스멜 분석, Streamlit 대시보드. 룰명·이슈 메시지 자동 한글 번역(deep-translator, 영구 캐싱)
- **핵심 모듈**: `scanner.py`, `scan_runner.py`(백그라운드 스레드, 파일 기반 진행상태), `sonar_client.py`(WebAPI), `sync_runner.py`(SFTP 동기화), `deploy_utils.py`(SSH 배포), `translator.py`+`translation_cache.json`(322KB), `config_store.py`, `folder_picker.py`(OS 네이티브 다이얼로그)
- **아키텍처 제약**: SonarQube는 로컬 PC 고정(원격 VM은 sudo 권한 없어 Elasticsearch `vm.max_map_count` 요구사항 미충족). Java 21(Temurin) 필요, `SONAR_JAVA_PATH`로 지정. 포트 2001(Streamlit)/2999(SonarQube)
- **2026-07-27 대비 변경사항**: **없음.** 단일 커밋(`0f218e7 Initial commit`)에서 working tree clean, 코드/설정 100% 동일 — "완성 후 유지보수 없이 고정 운영 중" 상태
- **일괄 실행**: `SonarGuard.bat` — SonarQube → SonarGuard → Claude Code 순으로 터미널 탭 자동 오픈

---

## 7. 해커톤/PoC 계열

### PrimerHackerthon — 해커톤 산출물 3종
- **kakaopaysecurities**(변경 없음): 카카오페이증권 AI 마이데이터 금융 에이전트. Codex 기반(`agent_runner.py`, `codex_agent.py`), `vector_db_mock.py`(파일명과 달리 규칙기반 딕셔너리 매칭)의 포트폴리오 수치를 그대로 인용. `SKILL.md`에 "수치 임의변경 금지", "위험등급 미검증 시 추천 중단", 금지 표현 목록까지 하드룰로 명시. `.env.example`, `logs/agent_trace/` 존재
- **musinsa**(변경 없음): 무신사 멀티모달 핏 매처. `main.py`(FastAPI)+`vector_db_mock.py`(4차원 vision_vector 결정론적 목업)+`query_parser.py`. `skills/fit-matcher/SKILL.md`에 패션 은어 매핑표+3섹션 고정 출력. "Self-Correction Loop"는 여전히 설계 문서화만 존재, 코드 없음
- **myrealtrip**(✨완전 상세분석 — **미구현 상태 확인**): `README.md`/`.codex-plugin/plugin.json` 빈 파일. 설계가 요구한 `vector_db_mock.py`, `logger.py`, `.mcp.json`, `SKILL.md`는 **실제로 생성되지 않음**. 유일한 실질 파일 `기초 설계_20260624.txt`는 완성 산출물이 아니라 Codex에게 던진 "설계 프롬프트" 원문(5대 기능: 가격비교/비용추이/시맨틱서칭/여행사주 게이미피케이션/Social Trend Score). 즉 프롬프트만 작성되고 코드는 하나도 생성되지 않은 프로젝트
  - 상위 `tools/`: `active_company.txt`(현재값 `musinsa`, 단순 텍스트 스위치)+`save_log_multi.py`(활성 회사별로 세션 트랜스크립트를 라우팅 저장, myrealtrip 폴더에 로그만 있고 소스코드가 없는 이유를 설명)

### pwc_poc
- 변경 있음(사소함): PDF 외에 `.claude/scheduled_tasks.lock`(세션 실행 아티팩트) 신규 생성. 실질 코드/문서는 여전히 PDF 1개뿐

### aipartner — 이실장 (부동산 AI 파트너), P_01/P_02/P_03
- **P_01 git 상태 진단**: 루트 gitlink SHA와 서브모듈 HEAD 완전 일치, `.gitmodules`도 `proptierShkim1/AiPartner`로 정상 전환 완료. `git status`의 `?` 표시는 오류가 아니라 **추적되지 않은 `.claude/` 디렉터리만 있는 clean 상태**를 나타내는 것(추적 파일 수정·미푸시 커밋 없음)
- **역할**: "이실장 — GraphRAG 아파트 추천". 두 데모 트랙 공존 — (1) `app_demo.py`(실제 FastAPI 백엔드와도 호환), (2) `demo/app.py`(오프라인 목업+로컬 LLM 셀프튜닝 스튜디오)
- **2026-07-27 대비 변경사항(정정+확장)**
  - 이전엔 "app_demo.py=오프라인 목업"이라 단정했으나, 실제로는 **`src/api/main.py`라는 진짜 GraphRAG FastAPI 서버가 완성**되어 있어 app_demo.py가 그것과도 계약을 공유함(둘 중 뭘 띄우느냐에 따라 실제/목업이 갈림)
  - **로컬 LLM 통합(Ollama/HF)+LoRA 셀프튜닝 파이프라인 전체 신규 추가**: `demo/lora_tuning.py`/`lora_eval.py`/`hf_local_client.py`/`ollama_client.py`, UI(`튜닝.py`, 데이터셋 생성→학습→비교→평가)까지 완결
- **Flow(설계, src/ 실제 구현)**: MOLIT 실거래 수집 → 단지 프로필 텍스트화+Voyage 임베딩 → Neo4j 벡터인덱스/그래프 적재 → Claude text2cypher+벡터검색 병렬(ThreadPoolExecutor) → 병합 후 Claude 리포트
- **Flow(오프라인 데모 트랙)**: 규칙 기반 필터링 → 로컬 LLM(선택 시 Ollama/HF+LoRA)로 섹션 텍스트 생성, 실패 시 규칙 기반 템플릿 폴백 → Streamlit UI. Neo4j/Claude API/Voyage 미사용
- **특이사항**: P_02/P_03 여전히 빈 폴더(미착수)

### JAVA — `P_01` (Java+React "board" 세탁소 지도 서비스)
- **역할(대폭 확장 확인)**: 초기 "지도 조회" 수준에서 고객(예약/즐겨찾기/리뷰/QnA/알림)·점주(매장관리/예약관리/영업시간/휴무일)·관리자(권한/계정상태/매장소유권 클레임 심사)까지 아우르는 3-롤 풀스택 서비스로 확장
- **스택**: Spring Boot 3.3.2(Java17)+JPA(H2 file)+Security(JWT)+WebSocket(STOMP)+**Spring Data Redis(신규 확인, 캐싱 계층 TTL 5분)**+proj4j+commons-csv. 프론트: React 19+Vite 8+TS+TanStack Query 5+react-hook-form+zod+react-leaflet 5+markercluster+Tailwind+vitest
- **규모**: domain 19종, controller 8종, service 16종(Redis 캐시 서비스 포함), repository 12종, dto 34종, exception 24종, security 7종. 프론트 pages 17개+components 12개+테스트 44개(백엔드 35+프론트 9)
- **2026-07-27 대비**: 실제 커밋은 7/22가 마지막(7/27 이후 신규 커밋 0건, 조사 시점에 이미 최신 상태). uncommitted 변경은 `.claude/scheduled_tasks.lock` 삭제 1건뿐(로직 무관)
- **⚠️ 미완성 기능 발견**: `docs/superpowers/plans/2026-07-22-guest-reservation.md`(게스트 비회원 예약 계획, Task 1~7) 중 **Task 1(User.isGuest 필드)만 커밋되고 나머지 6개 Task 전부 미구현** — GuestReservationController/Service, 프론트 게스트 예약 폼/조회, 관리자 게스트 배지 전부 코드베이스에 없음(grep으로 확인). 그 외 완료 기능(슈퍼관리자, 매장 영업시간, 휴무일)은 각 계획서 Task가 모두 완료됨
- **Flow**: 공공데이터포털 CSV → 좌표변환(TM→WGS84, proj4j) → JPA 엔티티 시딩 → React+Leaflet 검색(마커클러스터) → 영업시간·휴무일 제약 반영한 시간대 템플릿 기준 예약(`SlotBookingService`) → WebSocket(STOMP, JWT 핸드셰이크)으로 실시간 알림 → 리뷰/QnA → 점주 매장소유권 클레임 → 관리자 승인/반려
- **특이사항**: Redis 캐시 계층이 신규 추가되어 런타임에 Redis 서버 필요(미기동 시 캐시 관련 기능 실패 가능성). 최상위 `생활_세탁업.csv`는 런타임 미사용 참고용 사본(앱 구동 시 원격 데이터 재다운로드). 커밋 메시지가 "design spec → implementation plan → Task N" 패턴이라 `docs/superpowers/plans/`로 기능별 구현 진행률 추적 가능

---

## 8. 조사/실험 단계 (미완성 R&D)

### naver_marker_monitoring — 네이버 부동산 마커 API 조사 ✨신규 문서화
- **역할/목적**: 네이버 부동산 지도(`fin.land.naver.com/map`) 및 분양정보(`pre.land.naver.com`)의 마커/매물 변동 모니터링을 위한 API 리버스엔지니어링. 모니터링 로직(폴링/diff/알림) 자체는 아직 미구현, API 구조 파악 단계에서 중단. "네마모" 페르소나 프로젝트
- **조사된 API/스키마**: `pre.land.naver.com/api/*`(POST, plain HTTP, 쿠키 불필요) — `complex/detail`, `complex/schedule`, `complex/scale`, `complex/nearby`(마커 좌표 xpos/ypos), `complex/school`, `user/recentView`/`user/auth`(비로그인도 200). `complex/view`/`region/view`/`region/userView`는 400 에러로 파라미터 형식 미해결. `fin.land.naver.com/map`은 캡처 스크립트만 존재, 실제 결과 파일 없음
- **핵심 파일**: `scripts/capture-network.js`(headed Chrome+CDP, fin.land 대상), `scripts/capture-preland.js`(pre.land 대상, rate-limit 회피 위해 1회 방문만), `scripts/get-cookies.js`(세션 재현 테스트용, 결론 없음)
- **git 상태**: 독립 git 저장소 아님, 루트 저장소 기준 완전 미추적(untracked) — 커밋된 적 없음
- **진행상태**: `pre.land.naver.com`은 단일 방문 기준 스키마 확보 완료. `fin.land.naver.com/map`은 rate-limit/차단 우려로 실행 중단 추정. 쿠키 기반 순수 HTTP 재현 가능 여부 미검증. **모니터링/알림 파이프라인 자체는 전혀 없음**
- **⚠️ 재개 시 유의사항**: `fin.land.naver.com`은 헤드리스 모드에서 429(bot detection) 반환, headed 모드만 동작. 반복 호출 시 nginx 레벨 IP 차단(403) 위험이 코드 주석에 명시되어 있음 — **재실행 전 사용자 확인 필수, 무단 재개 금지**

---

## 9. 기타

- **AWS_**: 빈 폴더(변경 없음)
- **qdrant**: `qdrant.zip`(약 20.6MB) 압축파일만 존재, 압축 해제 흔적 없음(변경 없음)
- **백업**: AgentPortal/GosiAgent/LexAgent/PolicyAgent의 **2026년 6월 18~26일 시점 스냅샷**(현재 원본은 2026-08-27~28 최종수정, 약 2개월 전 버전). 백업엔 `.git`/`.claude`/`.superpowers`/`tests`/`docs`/`README.md` 등 개발 인프라가 전혀 없고 순수 런타임 파일만 존재. 백업 이후 공통적으로 세션/작업 관리, Teams 알림, RAG 평가, 접근 로그 등 운영 기능이 대거 추가됨(특히 LexAgent가 `chat_session_store.py`/`draft_store.py`/`job_store.py`/`scheduler.py`/`teams_notify.py`/`rag_evals/` 등 가장 큰 폭으로 발전, PolicyAgent도 대칭적으로 동일 패턴 추가)
- **FlightMap**: React 19+Vite 8+d3-geo 3.1 플라이트맵(서울→두바이→파리 대원항로 애니메이션). 로직은 `src/App.jsx`(172줄) 하나에 집중, 도시 3곳·항로 2구간이 하드코딩된 단일 데모. **완성도 낮음** — `dist/` 빌드 산출물 없음(프로덕션 빌드 한 번도 안 함), README도 Vite 템플릿 기본 문구 그대로, 자체 git 저장소 없이 최초 임포트(`b3ce999`) 이후 추가 커밋 전무 — 초기 스캐폴딩 이후 정체된 상태. `assets/hero.png`는 코드에서 미참조되는 잔재 파일

---

## 참고사항

- 대부분의 사내 에이전트(LexAgent/PolicyAgent/ProptierAI/GosiAgent/MarketInsight/AgentPortal/SonarGuard/**AiAxRadar/hana_p/day_work_system_6**)는 **동일한 패턴**을 공유: Streamlit 멀티페이지 + IP(또는 이름/로그인) 화이트리스트 권한 + `.env` 기반 시크릿 + SSH/SFTP 원격 배포 + Teams 웹훅 알림
- **IP 접근제어 정책이 프로젝트별로 갈라지는 추세**가 새로 관찰됨: LexAgent(관리자 최소 1명 강제 보장) vs PolicyAgent(제한 완전 철폐) vs AgentPortal(포털 화면은 개방, 관리 기능만 제한) — 통합 관리 시 각 프로젝트의 정책이 다름에 유의
- **아직 루트 저장소에 submodule로 등록되지 않은 독립 repo 3개**: AiAxRadar(`proptierShkim1/AiAxRadar`), hana_p(`proptierShkim1/Proptier_news`), day_work_system_6(`proptierShkim1/day_work_system_6`) — 필요 시 `.gitmodules`에 추가 등록 검토
- `data/`, `.env`, `qdrant_data/`, 가상환경 폴더는 대부분 프로젝트에서 git 미포함 — 새 환경에서 시작하려면 각 프로젝트 README의 "필수 세팅 사항" 절차를 따라야 함
- **여러 프로젝트에서 반복적으로 발견된 동일 버그 패턴**: qdrant-client 로컬모드의 `delete_collection()`이 Windows에서 직전 sqlite 연결이 GC되기 전이면 "조용히" 실패해 컬렉션 재생성 시 데이터가 계속 누적되는 문제 — LexAgent(953→18,562건까지 누적 확인 후 수정)와 PolicyAgent(다른 해결방식) 양쪽에서 독립적으로 발견·수정됨. Qdrant를 로컬 파일모드로 쓰는 다른 프로젝트(ModelFineLab 등)도 같은 리스크 보유 가능성 있음
- 남은 미상세 조사 항목: 없음(2026-08-31 기준 전 프로젝트 1차 상세조사 완료). 다만 naver_marker_monitoring은 실행 재개 금지 상태이므로 실제 동작 검증은 유보됨
