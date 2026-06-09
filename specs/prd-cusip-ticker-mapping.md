# 설계안 — CUSIP→ticker 매핑 (OpenFIGI) · insider_trade

작성일: 2026-06-09 · 모드: ralplan(설계 전용, 코드 미작성) · 상태: DRAFT(합의 루프 대상)
컨텍스트: [[context-cusip-ticker-mapping]] 참조

> ⚠️ 운영 메모: ralplan 역할 서브에이전트(Plan/general-purpose)가 최종 텍스트 반환에 반복 실패하여
> 합의 루프를 **인라인**으로 수행했다(Planner 초안 → Architect 반정립 → Critic 검증, 아래 §8에 기록).

---

## 1. 문제 정의

13F INFOTABLE은 종목을 **CUSIP + 발행사명 + (일부) FIGI**로만 식별한다. ticker·issuer CIK가 없다.
대시보드 "ticker별 수급"·집계(FR-034~036)가 동작하려면 **CUSIP→ticker(+issuer)** 매핑이 필요하다.
Form 4는 XML이 ticker+cik를 직접 주므로 본 설계 대상이 아니다. 대상 = **13F 및 13D/G 경로**.

검증된 방법론은 사내 `sec_13f` 프로젝트(`mappers/`)의 OpenFIGI 파이프라인이며, 이를 insider_trade의
**SQLite + get-or-create** 구조로 이식한다.

---

## 2. 결정 요약 (Deliberation Summary)

### Principles (비협상)
1. **캐시 우선·미스만 호출** — OpenFIGI 무료 한도(키 없음 10건/req·25req/10s) 안에서 운영. 외부 호출 멱등·최소화.
2. **음성 결과도 캐시** — 미상장/사모/채권 등 매핑 실패 CUSIP을 영구 재조회하지 않는다(부정 캐시).
3. **순수 클라이언트 / DB 분리** — OpenFIGI 클라이언트는 네트워크만, DB 캐시·get-or-create는 서비스 계층.
4. **재현성** — 매핑 출처(openfigi)·시각(UTC)·상태를 저장한다(INV-002/003).
5. **최소·외과적 변경** — 신규 의존성·테이블은 정당화될 때만. (CLAUDE.md 규칙 2·3)

### Decision Drivers (top 3)
1. **CUSIP↔issuer 도메인 정합성** — issuer(cik) 1 : N security(cusip, 보통주/우선주/클래스).
2. **캐시 정확성(부정 캐시 포함)** — 실패분 음성 캐시가 없으면 매 분기 재조회로 rate-limit 폭증.
3. **SDD 제약** — FR-020(12테이블 고정) 변경은 Spec Amendment Protocol 필요. 신규 의존성 최소화.

### Viable Options — 캐시 저장처 (핵심 긴장)

| | A. 신규 `securities_master`(cusip 키) | B. `issuer_master` 재사용(컬럼 추가 + cusip get-or-create) |
|--|--|--|
| 도메인 | security≠issuer 분리(정확) | security/issuer 혼재 |
| 부정 캐시 | map_status 컬럼으로 자연 수용 | issuer 행에 ticker NULL+status 부착(스멜) |
| FIGI/exchange/type 보관 | 전용 컬럼 깔끔 | issuer_master 비대화 |
| SPEC 영향 | **FR-020 12→13 개정 필요** | 컬럼 추가만(테이블 수 불변, 개정 경미/불필요) |
| cik unique 충돌 | 없음(cusip 키) | OpenFIGI-only 종목은 cik=NULL 다건 허용 의존 |
| sec_13f 충실도 | securities.parquet 마스터와 1:1 대응 | 구조 상이 |
| 비용 | 테이블 1개·init_db 시드 무관 | 마이그레이션 없음(가장 외과적) |

**권장: Option A (신규 `securities_master`).**
- 부정 캐시·FIGI·exchange·security_type·market_sector·map_status는 "증권 레퍼런스" 개념에 속하며
  issuer_master(=회사, cik 키)에 얹으면 의미가 오염된다(Principle 3).
- 검증된 sec_13f의 securities.parquet 마스터와 직접 대응 → 이식 리스크 최소.
- FR-020 개정(12→13)은 경계가 명확한 소폭 변경이며, **Spec Amendment Protocol이 정확히 이 용도**다.

**B 무효화 근거:** cik unique 컬럼에 cusip-기반 행을 섞으면 NULL-cik 다건에 의존해야 하고,
보통주/우선주가 동일 issuer로 접히며, 음성 캐시가 issuer_master를 오염시킨다. "테이블 추가 회피"라는
유일한 장점이 도메인 정합성·캐시 정확성을 상쇄하지 못한다. (단, 사용자가 SPEC 개정을 원치 않으면 폴백 가능.)

---

## 3. FR 초안 (SPEC.md 스타일)

> 신규 FR. 번호는 기존 충돌 없도록 제안하며, 최종 채번은 SPEC 반영 시 확정.

- **FR-014** 13F·13D/G 보유 종목은 CUSIP을 1차 식별자로 가지므로, **OpenFIGI `/v3/mapping`**(`idType=ID_CUSIP`)으로 CUSIP → (`ticker`, `figi`, `exchange`, `security_type`, `name`)을 매핑한다. 한 CUSIP의 다중 결과는 우선순위 규칙 **① `exchCode="US"` ∧ `marketSector="Equity"` → ② `marketSector="Equity"` → ③ 첫 결과**로 1건을 선택한다. 키 미사용 기준 **배치 10건 · 25 req/10초** 한도를 준수한다.
- **FR-015** CUSIP 매핑 결과는 `securities_master`에 **캐시**하며, **미캐시 CUSIP에 대해서만** OpenFIGI를 호출한다(멱등·중복호출 방지). 매핑 실패분(미상장·사모·채권 등)은 `map_status='unmapped'`로 **음성 캐시**하여 재조회를 막고 `ticker`는 **NULL로 보존**한다. INFOTABLE에 `FIGI`가 있으면 **폴백 식별자**로 사용한다.
- **FR-016** CUSIP↔ISIN 변환은 **ISO 6166 체크디짓(수식)** 으로 API 없이 계산한다(`cusip_to_isin`, `validate_cusip`). FR-011 정규화 헬퍼를 확장한다.
- **FR-020 (개정)** DB 스키마를 **13개 테이블**로 한다: 기존 12 + **`securities_master`**(CUSIP 키 증권 레퍼런스/매핑 캐시).
- **FR-023 (개정)** `crud`에 **`get_or_create_security`**(`cusip` 기준 get-or-create)를 추가한다.
- **INV-008 (신규)** 외부 식별자 매핑(OpenFIGI)은 **캐시 우선·미스만 호출**하고 **음성 결과도 캐시**하여 외부 API 호출을 멱등·최소화한다. 매핑 행은 출처(`map_source`)와 시각(`mapped_at`, UTC)을 저장한다(INV-002/003 연계).

---

## 4. 데이터 모델 — `securities_master` (신규)

```text
securities_master              # 6.x 증권 레퍼런스 / CUSIP 매핑 캐시
  security_id   PK int
  cusip         String(12)  UNIQUE, index     # 자연키 (get-or-create)
  isin          String(12)                    # 수식 파생(FR-016)
  figi          String(20)  index             # OpenFIGI 또는 INFOTABLE 폴백
  ticker        String(20)  index             # 매핑 실패 시 NULL
  name          String(255)
  exchange      String(50)                     # OpenFIGI exchCode
  security_type String(50)                     # OpenFIGI securityType
  market_sector String(50)                     # OpenFIGI marketSector
  map_status    String(20)                     # 'mapped' | 'unmapped' | 'error'
  map_source    String(50)  default 'openfigi'
  mapped_at     DateTime (UTC)                  # INV-003
  + TimestampMixin
```

- `holdings_13f`는 기존 `cusip`·`ticker`·`issuer_id` 컬럼 유지. 매핑은 적재 시 채운다(아래 §6).
- securities_master ↔ issuer_master 직접 FK는 두지 않는다(느슨 결합). 집계 앵커는 기존대로 issuer/ticker.

---

## 5. 서비스 인터페이스 (의사코드 — 시그니처만)

### 5.1 `src/collectors/openfigi_client.py` — thin HTTP 클라이언트 (DB 없음)
```python
# settings.OPENFIGI_* 사용. verify=True (pip_system_certs가 Somansa CA 신뢰 → SSL_VERIFY 해킹 불필요).
# 재시도는 edgar_client식 수동 지수백오프 재사용(neue dep 없음). 429는 Retry-After 존중.

class OpenFigiClient:
    def __init__(self, api_key=None, request_delay=None, max_retries=4): ...
    def _best_result(self, results: list[dict]) -> dict | None: ...   # US+Equity → Equity → first
    def map_cusips(self, cusips: list[str]) -> dict[str, dict]: ...
        # 반환 {cusip: {ticker, figi, exchange, security_type, market_sector, name}}
        # 실패/미매핑 cusip은 결과에서 제외(서비스가 음성 캐시 처리)
```

### 5.2 `src/services/securities.py` — DB 캐시·resolver
```python
def prime_securities(db, cusips: Iterable[str]) -> dict[str, models.SecuritiesMaster]:
    # 1) 입력 정제: strip/upper/len==9/unique
    # 2) securities_master에서 캐시 히트 조회
    # 3) 미스만 OpenFigiClient.map_cusips(배치) 호출
    # 4) get_or_create_security 로 upsert: 성공=mapped, 무응답=unmapped(음성), 예외=error
    #    isin = cusip_to_isin(cusip) (FR-016), mapped_at=UTC
    # 5) db.commit(); 전체(cusip→row) 반환
    # → 13F 적재 전에 한 번 호출해 이후 행별 lookup을 전부 캐시히트로 만든다.

def resolve_cusip(db, cusip, *, figi_fallback=None) -> models.SecuritiesMaster | None:
    # 캐시 단건 조회. 미스면 prime_securities([cusip])에 위임.
    # OpenFIGI 무응답이지만 figi_fallback(INFOTABLE FIGI) 있으면 figi만 채워 부분 매핑.
```

### 5.3 `src/db/crud.py` (확장)
```python
def get_or_create_security(db, *, cusip, **fields) -> models.SecuritiesMaster:
    # cusip 자연키 get-or-create (get_or_create_issuer 패턴 동일). flush 후 반환.
```

### 5.4 `src/services/normalize.py` (확장, FR-016)
```python
def cusip_to_isin(cusip: str, country="US") -> str: ...   # ISO 6166 Luhn (API 불필요)
def validate_cusip(cusip: str) -> bool: ...               # 체크디짓 검증
```

### 5.5 13F 적재 wiring (Phase 3, 본 설계의 소비처)
```text
thirteen_f_parser  → holding dict[{cusip, name, figi(infotable), value, shares, ...}]
        ↓
loader(crud):
  1. cusips = {h.cusip for h in holdings}
  2. sec_map = prime_securities(db, cusips)            # 배치 매핑 1회
  3. for h in holdings:
       m = sec_map.get(normalize_cusip(h.cusip))
       issuer = get_or_create_issuer(db, ticker=m.ticker, company_name=m.name)  # m 없으면 name만
       holdings_13f(cusip=h.cusip, ticker=m.ticker if m else None,
                    issuer_id=issuer.issuer_id, source_url=..., ...)            # INV-002
```

---

## 6. 의존성·설정 결정

- **신규 의존성 없음.** `tenacity`(sec_13f가 쓰던 것) 대신 **edgar_client식 수동 지수백오프**를 재사용한다.
  근거: 외과적·의존성 최소(Principle 5), 코드 스타일 일관, 429 처리도 동일 루프에 흡수.
- **`settings.py` 추가** (pydantic-settings, INV-007):
  ```python
  openfigi_base_url: str = "https://api.openfigi.com/v3"
  openfigi_api_key: str = ""              # 있으면 배치 100·250req/10s
  openfigi_request_delay: float = 0.25    # 키 없음 보수값
  openfigi_max_retries: int = 4
  ```
  배치 크기는 `api_key` 유무로 파생(10 또는 100).
- **SSL: `verify=True` 유지.** pip_system_certs가 Windows 저장소(Somansa CA)를 신뢰하므로
  `api.openfigi.com`도 기본 검증으로 통과한다. `SSL_VERIFY=False`/`disable_warnings` 도입 금지(Principle).

---

## 7. 수용 기준(테스트 가능) · 검증

> SDD: Test Designer가 아래를 **실패 테스트**로 먼저 작성(FR/INV 주석). 전부 **오프라인**(OpenFIGI mock + in-memory SQLite).

- **AC1** (FR-014) 다중 결과 fixture에서 `_best_result`가 US+Equity를 선택. (단위, 네트워크 없음)
- **AC2** (FR-014) `map_cusips`가 입력을 ≤10건 배치로 쪼개 호출·병합. (`_post_mapping` mock)
- **AC3** (FR-015) `prime_securities`는 캐시 미스만 OpenFIGI 호출; **2회차 실행 = 0 호출**(멱등).
- **AC4** (FR-015) 무응답 CUSIP → `map_status='unmapped'`, `ticker IS NULL`, 재실행 시 재조회 안 함.
- **AC5** (FR-015) OpenFIGI 무응답 + INFOTABLE FIGI 존재 → `figi` 폴백 채움.
- **AC6** (FR-016) `cusip_to_isin('037833100')=='US0378331005'`; `validate_cusip`가 잘못된 체크디짓 거부.
- **AC7** (wiring) 13F 로더가 `holdings_13f.ticker`·`issuer_id`를 매핑에서 채움; `get_or_create_security` cusip 멱등.
- **AC8** (INV-003/007) `mapped_at` UTC 저장; 클라이언트가 `settings` 단일 인스턴스 사용.

**검증 절차**
1. `pytest tests/test_securities_mapping.py`(mock+in-memory) — AC1~8 통과.
2. `python -m compileall config src scripts tests` + 기존 스위트(14 passed) 그린 유지.
3. (선택·수동 게이트) 라이브 스모크: `try/INFOTABLE.tsv`에서 실제 CUSIP 20건 `prime_securities` →
   ≥80% mapped, TSLA CUSIP→TSLA 확인. 사내망 SSL 통과도 함께 실증.

---

## 8. 합의 루프 기록 (인라인 수행)

### Architect — 반정립(steelman antithesis)
- **T1 (테이블 추가 반대):** FR-020은 "12테이블"을 명시적 불변식으로 든다. 13번째 테이블은 SPEC의
  안정성 약속을 깬다. issuer_master 컬럼 추가(Option B)면 개정 없이 끝난다.
  - *Synthesis:* 컬럼 추가도 SPEC(§6 스키마)을 건드린다 → 어차피 개정. 그렇다면 도메인상 옳은
    테이블 분리가 낫다. 단 **사용자에게 12→13 개정을 명시 승인**받는 것을 게이트로 둔다.
- **T2 (배치 vs 단건 긴장):** `resolve_cusip` 단건 경로가 열려 있으면 개발자가 루프에서 호출해
  rate-limit을 터뜨린다. → *완화:* 단건은 내부적으로 `prime_securities`에 위임하고, **적재 진입점은
  반드시 배치 prime을 먼저** 호출하도록 wiring을 규정(§5.5). 문서·테스트(AC2/AC3)로 강제.
- **T3 (음성 캐시 무한화 위험):** 미상장이 후일 상장되면 음성 캐시가 영구 오답. → *완화:* `mapped_at`
  기준 **TTL 재시도**(예: unmapped는 N일 후 1회 재시도)를 후속(Follow-up)으로 명시. MVP는 수동 무효화 허용.
- **T4 (best_result 미국 편향):** US+Equity 우선은 해외 ADR/이중상장에서 오선택 가능. sec_13f 검증값이라
  수용하되, exchange를 저장(추적성)하고 이상 시 룰 조정 여지를 남긴다.

### Critic — 검증
- 원칙-옵션 정합성: ✅ (캐시우선·음성캐시·분리·재현·외과성 모두 설계에 반영).
- 대안 공정성: ✅ Option B를 동등 비교 후 무효화 근거 제시. 사용자 거부 시 폴백 명시.
- 리스크 완화: ✅ T2(배치 강제)·T3(TTL follow-up)·SSL(verify 유지) 구체화.
- 테스트 가능 수용기준: ✅ AC1~8 전부 오프라인 검증 가능, FR/INV 참조.
- 검증 절차: ✅ pytest+compileall+선택적 라이브 스모크.
- **남은 게이트:** FR-020 12→13 개정은 **사용자 승인 필요**(Spec Amendment Protocol). 이 승인 전에는
  구현 착수 불가. → **Critic 판정: APPROVE(조건부)** — 설계는 합의. 구현 전 SPEC 개정 승인이 선행 조건.

---

## 9. ADR

- **Decision:** OpenFIGI `/v3/mapping` 기반 CUSIP→ticker 매핑을, **신규 `securities_master`(cusip 키) DB 캐시**
  + `services/securities.py` resolver + `collectors/openfigi_client.py` thin client로 구성. 배치 prime 후
  행별 캐시히트 적재. 음성 캐시·FIGI 폴백·수식 ISIN 포함. 신규 의존성 없음, SSL verify=True 유지.
- **Drivers:** 도메인 정합성 / 캐시 정확성(음성 포함) / 무료 한도 운영 / 외과적 변경.
- **Alternatives:** (B) issuer_master 재사용 — 무효화: cik 충돌·의미 오염·음성캐시 스멜.
  (tenacity 도입) — 무효화: 의존성 불필요, 기존 백오프 재사용.
- **Why chosen:** sec_13f 검증 파이프라인에 가장 충실하면서 SDD 불변식과 충돌 최소, 무료 한도 안전.
- **Consequences:** FR-020 12→13 개정(사용자 승인 필요). securities_master 1개 추가. Phase 3 13F 적재가
  본 서비스에 의존.
- **Follow-ups:** ① 음성 캐시 TTL 재시도 ② OpenFIGI API 키 도입 시 배치 100 전환 ③ best_result 해외상장 룰 튜닝
  ④ 13D/G 적재도 동일 resolver 재사용.

---

## 10. 실행 핸드오프

본 문서는 **설계 합의안**이다. 구현은 별도 단계이며, **선행 조건**:
1. 사용자: **FR-020 12→13 개정 승인**(Spec Amendment Protocol).
2. 사용자: "구현해/Phase 3 진행" 명시 지시(CLAUDE.md 규칙 5).
이후 Test Designer(실패 테스트) → Spec Reviewer(pre) → Developer 순으로 진행.
