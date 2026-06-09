# SPEC.md — Global Ownership & Insider Flow Dashboard

> 본 문서는 프로젝트의 **단일 진실 원천(ground truth)** 이다.
> 모든 설계·코드·테스트는 여기의 번호화된 요구사항(FR-xxx) 또는 불변식(INV-xxx)으로 추적되어야 한다.
> 수정은 사용자 승인(diff 승인)을 거친다 — `AGENTS.md`의 Spec Amendment Protocol 참조.

**버전:** v0.1.0
**최종 개정:** 2026-06-08 (최초 명문화 — 기존 `CLAUDE.md` 서술 요구사항을 FR로 번호화)
**SOP:** https://github.com/stel1os/ai-sdd-sop (v1.3)

---

## 0. 목적 (Mission)

미국 상장기업의 **Form 4(내부자 거래)**, **13F(기관 보유)**, **13D/13G(대량보유)** 공시를
주기적으로 수집·정제·저장하고 사내 대시보드로 시각화한다. 최종 사용자는 운용부서
펀드매니저·애널리스트·ETF 운용 담당자이며, 단순 조회가 아니라 다음 질문에 답하는 것이 목표:

- 내부자가 **사는가/파는가** (그리고 그 매도가 진짜 부정 신호인가)
- 기관 비중이 **느는가/주는가**
- **테마별 수급 강도**는 어떤가

---

## 1. 범위 (Scope)

**대상(In scope):** SEC EDGAR 공시 수집 → 정규화 → 사내 DB 적재 → 집계/스코어링 → API → 대시보드,
그리고 상시가동 자동 최신화(스케줄러).

**비대상(Out of scope, 현 버전):** 비-EDGAR 데이터 원천, 실시간 틱 데이터, 주문/체결 연동.
AI 이상탐지(FR-070대)는 **설계 미승인 신규 범위**로, 별도 설계 승인 전까지 구현하지 않는다.

---

## 2. 기능 요구사항 (Functional Requirements)

### 2.1 데이터 수집 (Collection)

- **FR-001** 데이터 원천은 **SEC EDGAR 공식**만 사용한다 (secform4.com 등 서드파티 금지). 근거: Form 4 구조화 XML 제공, robots/ToS 이슈 없음, 13F/13D/G를 한 곳에서 수집.
- **FR-002** **Form 4** (내부자 거래) 수집기를 제공한다. 검증 대상 기준 CIK = Tesla `1318605`.
- **FR-003** **13F** (기관 보유) 수집기를 제공한다. 분기 지연(분기말+45일), 롱 포지션·13(f) securities만 포함.
- **FR-004** **13D/13G** (대량보유 이벤트) 수집기를 제공한다.
- **FR-005** 모든 EDGAR HTTP 요청은 공통 `EdgarClient`를 경유하며, **식별 가능한 User-Agent(연락 이메일)를 강제**하고 **초당 10건 이하** rate-limit을 적용한다. User-Agent 미설정 시 라이브 호출은 실패해야 한다(SEC 403).
- **FR-006** 수집한 **원본(raw)** 은 재처리용으로 `data/raw/{form4,13f,13dg}/` 에 보관한다.
- **FR-007** Collector는 **정규화 dict 리스트를 반환만** 하고, **DB 저장은 호출 측(scripts/service)** 이 담당한다 (계층 계약).

### 2.2 파싱·정규화 (Parsing & Normalization)

- **FR-010** Form 4 파서는 원본 XML/HTML을 정규화 dict로 변환하며, 거래코드 분류 기준표 `TRANSACTION_CODE_MAP`(P/S/A/M/F/G → 매수·매도·옵션행사·세금)을 사용한다. 파서는 **순수 함수**여야 한다.
- **FR-011** CIK / ticker / CUSIP / 날짜를 표준화하는 정규화 헬퍼를 제공한다 (`normalize_cik`, `pad_cik`, `normalize_ticker`, `parse_date`).
- **FR-012** **13F `value` 단위 정규화:** filing_date 기준 **2023-01-03 이후 제출분 = 달러, 이전 = 천달러**. `market_value`를 절대금액으로 저장할 때 이 경계로 단위를 정규화한다.
- **FR-013** Form 4 거래에 `is_planned_trade`(10b5-1) / `is_option_exercise` / `is_open_market` 플래그를 부여한다. 매도가 항상 부정 신호가 아님을 데이터로 구분할 수 있어야 한다.
- **FR-014** 13F·13D/G 보유 종목은 CUSIP을 1차 식별자로 가지므로, **OpenFIGI `/v3/mapping`**(`idType=ID_CUSIP`)로 CUSIP → (`ticker`, `figi`, `exchange`, `security_type`, `name`)을 매핑한다. 한 CUSIP의 다중 결과는 우선순위 **① `exchCode="US"` ∧ `marketSector="Equity"` → ② `marketSector="Equity"` → ③ 첫 결과**로 1건을 선택한다. 키 미사용 기준 **배치 10건 · 25 req/10초** 한도를 준수하며, SSL은 `verify=True`를 유지한다(사내 프록시 CA는 시스템 신뢰저장소 경유). Form 4는 XML이 ticker·CIK를 직접 제공하므로 본 매핑 대상이 아니다. (2026-06-09 개정 추가)
- **FR-015** CUSIP 매핑 결과는 **`securities_master`(cusip 자연키)** 에 캐시하며, **미캐시 CUSIP에 대해서만** OpenFIGI를 호출한다(멱등·중복호출 방지). 매핑 실패분(미상장·사모·채권 등)은 **`map_status='unmapped'` 음성 캐시**로 재조회를 막고 `ticker`는 **NULL로 보존**한다. INFOTABLE에 `FIGI`가 있으면 **폴백 식별자**로 사용한다. 적재 진입점은 행별 조회 전 **배치 prime**(미스 일괄 매핑)을 먼저 호출한다. (2026-06-09 개정 추가)
- **FR-016** CUSIP↔ISIN 변환은 **ISO 6166 체크디짓(수식)** 으로 API 없이 계산한다(`cusip_to_isin`, `validate_cusip`). FR-011 정규화 헬퍼를 확장한다. (2026-06-09 개정 추가)

### 2.3 데이터베이스 (Persistence)

- **FR-020** DB 스키마는 **13개 테이블**로 구성된다: `issuer_master`, `investor_master`, `insider_master`, `filing_events`, `insider_transactions`, `holdings_13f`, `holdings_13f_changes`, `beneficial_ownership_events`, `stock_signal_daily`, `theme_master`, `theme_constituents`, `theme_signal_daily`, **`securities_master`**. ※ `securities_master`(CUSIP 키 증권 레퍼런스/OpenFIGI 매핑 캐시)는 **2026-06-09 Spec Amendment**로 12→13 추가됨 (FR-014/015 연계).
- **FR-021** MVP DB는 **SQLite**, 단 모델은 **DB 비종속**으로 설계해 `DATABASE_URL`만 바꾸면 PostgreSQL로 전환 가능해야 한다. `settings.is_sqlite`로 분기.
- **FR-022** `init_db`는 테이블 생성 + 예시 테마 10건 시드를 수행하며 **멱등(idempotent)** 이어야 한다 (재실행 시 중복/에러 없음).
- **FR-023** `crud`는 마스터 테이블 **get-or-create**(issuer / investor / insider / **security**[`cusip` 자연키, 2026-06-09 추가]), `filing_exists`(=`accession_number` 기준 중복방지), ticker별 조회를 제공한다.

### 2.4 집계·스코어링 (Aggregation & Scoring)

- **FR-030** `final_ownership_score`는 config 가중치의 **가중합**으로 계산한다. 기본 가중치 = insider 0.4 / institutional 0.4 / beneficial 0.2.
- **FR-031** 내부자 신호 세부 점수(`insider_signal`)를 산출한다.
- **FR-032** 기관 누적/이탈 점수(`institutional_accumulation`)를 산출한다.
- **FR-033** 대량보유 점수(`beneficial_ownership`)를 산출한다.
- **FR-034** 13F 분기 간 **보유 변화**(`holdings_13f_changes`)를 집계한다.
- **FR-035** 일간 종목 신호(`stock_signal_daily`)를 집계한다.
- **FR-036** 테마별 신호(`theme_signal_daily`)를 집계한다.

### 2.5 API

- **FR-040** FastAPI `main.py`가 5개 라우터(issuers / investors / insider / holdings / events)를 통합한다.
- **FR-041** `/insider/transactions?ticker=` 는 `crud`와 연결되어 데이터 적재 시 즉시 동작한다.

### 2.6 대시보드 (Dashboard)

- **FR-050** Streamlit **멀티페이지** 대시보드를 제공한다. `app.py`(홈, DB 연결확인) + `pages/01~06` 자동 멀티페이지.
- **FR-051** 6개 화면: `01_overview`, `02_stock_view`, `03_investor_view`, `04_insider_view`, `05_13d_13g_events`, `06_theme_view`.
- **FR-052** `02_stock_view`는 ticker 입력 → 내부자 거래 테이블 조회가 wiring되어야 한다.
- **FR-053** UI는 도메인 함정을 명시한다: ⓐ 13F는 분기 지연·롱 only, ⓑ Form 4 매도는 거래코드/설명과 함께 표시(항상 부정 신호 아님).

### 2.7 스케줄러 (Always-on Automation)

- **FR-060** APScheduler 기반 잡: Form4 **1h** / 13D·G **1~3h** / 13F **1d** / aggregate. `build_scheduler`로 구성.
- **FR-061** 상시가동 프로세스로 동작하며(데몬/서비스), 멱등·중복방지(`accession_number`)·실패복구를 보장한다.

### 2.8 AI 이상탐지 (신규 범위 — 설계 미승인)

> ⚠️ 아래 FR은 **DRAFT** 상태다. 코드베이스에 전무하며 설계·로드맵에 없다.
> 별도 설계 문서(`specs/`) 승인 전까지 **구현 금지**. 현재는 "도입 시 검증해야 할 계약"만 정의한다.

- **FR-070 (DRAFT)** 대시보드 일부 박스에 LLM 기반 이상탐지 결과를 렌더링한다. 도입 시 계약: 입력 지표(내부자 대량매도 / 13F 급증·급감 / 13D·G 신규 5%) · 트리거(룰 vs LLM) · LLM 호출(모델·프롬프트·비용·지연·실패 fallback) · 출력 렌더링 · **오탐/환각 가드(근거 `source_url` 첨부)**.

---

## 3. 구조적 불변식 (Structural Invariants)

테스트는 FR 외에 아래 불변식으로도 추적될 수 있다.

- **INV-001** 금액·주식수는 부동소수 오차 방지를 위해 **`Numeric`** 으로 저장한다.
- **INV-002** 모든 상세 테이블은 `source_url`을 저장하고, 계산은 재현 가능해야 한다.
- **INV-003** 저장 시각은 **UTC**, 화면 표시는 **KST**(`DISPLAY_TIMEZONE`)로 구분한다.
- **INV-004** 공시 중복 저장 방지는 **`accession_number`** 기준이다.
- **INV-005** 패키지는 설치형이 아니라 **프로젝트 루트 기준 절대 import**(`from src...`, `from config...`)를 쓴다 → 스크립트/대시보드는 반드시 루트에서 실행.
- **INV-006** Windows cp949 콘솔: 스크립트 stdout에 **이모지 금지**(`UnicodeEncodeError`). 대시보드(브라우저 UTF-8)는 무관.
- **INV-007** `settings`(pydantic-settings) **단일 인스턴스**를 모든 모듈이 `from config.settings import settings`로 공유한다.
- **INV-008** 외부 식별자 매핑(OpenFIGI)은 **캐시 우선·미스만 호출**하고 **음성 결과(`unmapped`)도 캐시**해 외부 API 호출을 멱등·최소화한다. 매핑 행은 출처(`map_source`)·시각(`mapped_at`, UTC)을 저장한다(INV-002/003 연계). (2026-06-09 추가)

---

## 4. 비기능 요구사항 (Non-Functional)

- **NFR-001** SEC EDGAR 규정(User-Agent·rate-limit) 준수는 모든 수집 경로에서 위반 0건이어야 한다.
- **NFR-002** raw 데이터는 손실 없이 보관되어 재처리 가능해야 한다.
- **NFR-003** DB는 SQLite ↔ PostgreSQL 전환 시 모델 코드 변경이 없어야 한다.

---

## 5. FR ↔ Phase 추적 매트릭스

| Phase | 내용 | 관련 FR |
|---|---|---|
| 1 ✅ | 골격/DB/빈 대시보드 | FR-020~023, FR-040, FR-050~051, INV-* |
| 2 | Form 4 수집기+파서 | FR-002, FR-005~007, FR-010, FR-013 |
| 3 | 13F 수집기+보유변화 | FR-003, FR-012, FR-034 |
| 4 | 13D/13G 수집기+이벤트 | FR-004 |
| 5 | Aggregation & Scoring | FR-030~036 |
| 6 | 대시보드 6화면 | FR-051~053, FR-041 |
| 7 | APScheduler | FR-060~061 |
| 8 | Docker 호스팅 | NFR-003 |
| (신규) | AI 이상탐지 | FR-070 (DRAFT, 미승인) |

---

## 6. 개정 이력 (Revision Notes)

- **2026-06-08 v0.1.0** — 최초 명문화. 기존 `CLAUDE.md` 내 서술적 요구사항·도메인 주의사항을 FR/INV로 번호화. AI 이상탐지를 DRAFT 범위로 분리. (근거: 2026-06-08 코드베이스 실측 + `.omc/plans/pipeline-verification-plan.md` Gap 분석)
