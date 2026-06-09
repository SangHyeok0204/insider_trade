# Context Snapshot — CUSIP→ticker 매핑 설계 (OpenFIGI)

작성일: 2026-06-09 · 모드: ralplan (설계만, 코드 미작성)

## Task statement
사용자가 `sec_13f` 프로젝트에서 검증한 OpenFIGI CUSIP→ticker 매핑 방법론을,
insider_trade(`ownership_dashboard`) 구조(SQLite + get-or-create)에 맞춘 **설계안**으로 작성한다.
산출물: (1) SPEC FR 초안, (2) 매핑 서비스 인터페이스 설계. **구현 코드는 쓰지 않는다.**

## Desired outcome
13F(및 향후 13D/G) 보유 종목이 CUSIP만 가질 때, ticker/issuer로 신뢰성 있게 매핑되어
대시보드 "ticker별 수급"이 동작하도록 하는 설계. 무료 OpenFIGI 한도 안에서 운영 가능해야 함.

## Known facts / evidence (이번 세션에서 직접 확인)
- `try/` 데이터 = SEC 공식 13F 데이터셋 정품(2026 3~5월, `01mar2026-31may2026_form13f.zip`).
  INFOTABLE 컬럼: ACCESSION_NUMBER, NAMEOFISSUER, TITLEOFCLASS, **CUSIP**, **FIGI**, VALUE,
  SSHPRNAMT, SSHPRNAMTTYPE, PUTCALL, INVESTMENTDISCRETION, OTHERMANAGER, VOTING_AUTH_*.
  → **ticker 없음, issuer CIK 없음.** FIGI는 일부 행에 존재.
- insider_trade 모델:
  - `issuer_master`: issuer_id(PK), ticker(idx), **cik(unique,idx)**, **cusip(idx)**, isin, figi 없음→ 확인필요,
    company_name, exchange, sector, industry, theme, country. (models.py:52-65)
    ※ figi 컬럼 존재 여부: issuer_master에는 figi 컬럼 **없음**(ticker/cik/cusip/isin만). 재확인 필요.
  - `holdings_13f`: holding_id(PK), filing_id, investor_id, **issuer_id(FK)**, report_date,
    filing_date, **ticker(idx)**, **cusip(idx)**, company_name, shares, market_value,
    portfolio_weight, put_call, investment_discretion, voting_authority, source_url. (models.py:152-170)
  - 12테이블 고정(FR-020). 신규 테이블 추가 = SPEC 개정 필요.
- crud get-or-create 패턴: `get_or_create_issuer(cik 우선 → ticker)`, `get_or_create_insider`,
  `get_or_create_investor`. flush 후 반환. (crud.py:22-47)
- settings: pydantic-settings 단일 인스턴스(INV-007). DB/SEC/score weight 등. OpenFIGI 설정 없음.
- requirements: requests, pandas, SQLAlchemy 있음. **tenacity 없음.** loguru 있음.
- SSL: 사내망 Somansa MITM. venv에 `pip_system_certs` 설치됨 → requests `verify=True` 기본값으로
  data.sec.gov·github 200 실증. **api.openfigi.com도 verify=True로 동작 예상(SSL_VERIFY=False 불필요).**
- Form 4 경로는 ticker+cik를 XML에서 직접 제공 → 매핑 불필요. 본 설계 대상은 13F/13D·G(CUSIP) 경로.

## sec_13f 차용 방법론 (검증됨)
- `POST https://api.openfigi.com/v3/mapping`, payload `[{"idType":"ID_CUSIP","idValue":cusip}]`.
- 배치: 키 없음 10개/req·25req/10s, 키 있음 100개/req. throttle로 간격 강제.
- `_best_result` 우선순위: exchCode=="US" & marketSector=="Equity" → marketSector=="Equity" → 첫째.
- 추출: ticker, figi, exchange(exchCode), asset_type(securityType), name.
- **캐싱 필수**: cusip_map.parquet에 미캐시 CUSIP만 조회. (insider_trade에선 DB 테이블로 대체)
- CUSIP→ISIN: 수식(ISO 6166 Luhn), API 불필요. validate_cusip 체크디짓.
- 입력 정제: dropna→strip→upper→len==9→unique.
- 재시도: tenacity 지수백오프 4회 + 429 Retry-After 존중.

## Constraints
- CLAUDE.md 규칙 3(surgical) / 5(실구현은 사용자 지시 전까지 금지, 설계는 OK).
- INV-001 Numeric, INV-002 source_url, INV-004 accession 중복방지, INV-007 settings 단일.
- FR-020 12테이블 고정 → 테이블 추가 시 Spec Amendment Protocol.
- 무료 OpenFIGI 한도(키 없음 기준) 안에서 운영.

## Unknowns / open questions
1. 매핑 캐시 저장처: `issuer_master` 재사용 vs 신규 `securities_master`/`cusip_map` 테이블(SPEC 개정).
   - issuer(cik) 1 : N securities(cusip) 관계(보통주/우선주/클래스). issuer_master는 cik unique라
     cusip 다건을 한 issuer에 담기 어려움 → 개념 충돌 가능.
2. 서비스 위치: `collectors/openfigi_client.py`(thin client) + `services/securities.py`(resolve/cache)?
3. tenacity 신규 의존 추가 vs edgar_client식 수동 백오프 재사용.
4. OpenFIGI API 키 사용 여부(무키 운영 시 처리량).
5. 매핑 실패(미상장/사모/채권) CUSIP 처리: ticker NULL 보존 + FIGI 폴백?

## Likely touchpoints
- SPEC.md (FR 신설), models.py(issuer_master figi 컬럼/신규 테이블 여부), crud.py(get-or-create 확장),
  config/settings.py(OPENFIGI_*), requirements.txt(tenacity?), src/services/ 또는 src/collectors/(신규 모듈),
  13F 적재 wiring(Phase 3), tests/.
