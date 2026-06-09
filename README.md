# Global Ownership & Insider Flow Dashboard
### 미국 기관보유·내부자거래 모니터링 대시보드

미국 상장기업의 **Form 4(내부자 거래)**, **13F(기관 보유)**, **13D/13G(대량보유)** 공시를
주기적으로 수집·정제·저장하고, 사내에서 조회 가능한 대시보드로 시각화하는 시스템.

> **현재 상태: 스캐폴드(골격) 단계 — MVP1 진행 중**
> 폴더 구조 / 설정 / DB 모델 / 빈 대시보드까지 동작합니다.
> 데이터 수집기(Form 4 → 13F → 13D/13G)는 Phase 별로 채워집니다.

---

## 주요 결정 사항

| 항목 | 선택 | 비고 |
|------|------|------|
| 데이터 원천 | **SEC EDGAR 공식** | Form 4 는 구조화 XML. robots/ToS 이슈 없음 (User-Agent 필요) |
| MVP DB | **SQLite** | 설치 불필요. 모델은 DB 비종속 → `DATABASE_URL` 만 바꾸면 PostgreSQL 전환 |
| 대시보드 | **Streamlit** | 멀티페이지 (`src/dashboard/pages/`) |

> ⚠️ SEC EDGAR 는 연락처가 포함된 `User-Agent` 를 요구합니다.
> `.env` 의 `SEC_USER_AGENT` 를 **반드시 본인/회사 연락처로 변경**하세요.

---

## 빠른 시작 (MVP1)

프로젝트 루트(`ownership_dashboard/`)에서 실행합니다.

```bash
# 1. 가상환경 생성
python -m venv .venv

# 2. 활성화
#   Windows (PowerShell)
.venv\Scripts\Activate.ps1
#   Mac/Linux
source .venv/bin/activate

# 3. 패키지 설치
pip install -r requirements.txt

# 4. 환경변수 설정 (.env 생성 후 SEC_USER_AGENT 수정)
copy .env.example .env        # Windows
# cp .env.example .env        # Mac/Linux

# 5. DB 초기화 (SQLite 파일 생성 + 테이블 + 예시 테마 시드)
python scripts/init_db.py

# 6. 대시보드 실행
streamlit run src/dashboard/app.py
```

### (선택) API 서버 실행
```bash
uvicorn src.api.main:app --reload --port 8000
# http://localhost:8000/docs
```

### 수집 스크립트 (Phase 별 구현 후 동작)
```bash
python scripts/run_form4_collection.py --cik 1318605   # Tesla (Phase 2)
python scripts/run_13f_collection.py --cik <investor>  # (Phase 3)
python scripts/run_13dg_collection.py                  # (Phase 4)
python scripts/run_all_jobs.py                         # 스케줄러 (Phase 7)
```

### 테스트
```bash
pytest
```

---

## PostgreSQL 로 전환 (선택)

```bash
docker compose up -d db
```
`.env` 의 `DATABASE_URL` 을 아래로 변경 후 `python scripts/init_db.py` 재실행:
```
DATABASE_URL=postgresql+psycopg2://ownership:ownership@localhost:5432/ownership
```

---

## 폴더 구조

```
ownership_dashboard/
├── config/settings.py          # pydantic-settings 전역 설정
├── data/raw/ , data/processed/ # 원본/가공 데이터 (raw 보관)
├── src/
│   ├── collectors/             # EDGAR 수집기 (base, edgar_client, form4/13f/13dg)
│   ├── parsers/                # XML/HTML → 정규화 dict
│   ├── db/                     # database, models, schemas, crud
│   ├── services/               # normalize, scoring, aggregation, alerts
│   ├── api/                    # FastAPI (main + routes)
│   ├── dashboard/              # Streamlit (app + pages + components)
│   └── scheduler/              # APScheduler jobs
├── scripts/                    # init_db, run_*_collection, run_all_jobs
└── tests/
```

---

## 개발 로드맵 (Phase)

| Phase | 내용 | 상태 |
|-------|------|------|
| 1 | 프로젝트 골격 / DB / 빈 대시보드 | ✅ (본 단계) |
| 2 | Form 4 수집기 + 파서 (Tesla CIK 1318605) | ⬜ |
| 3 | 13F 수집기 + 보유 변화 계산 | ⬜ |
| 4 | 13D/13G 수집기 + 이벤트 | ⬜ |
| 5 | Aggregation & Scoring | ⬜ |
| 6 | 대시보드 6개 화면 | ⬜ |
| 7 | APScheduler 자동 수집 | ⬜ |
| 8 | Docker 사내 호스팅 | ⬜ |

---

## 구현 시 주의사항

- 원천 요청 시 rate limit 준수 (`SEC_REQUEST_DELAY`), raw 데이터 보관(재처리용).
- 중복 저장 방지: `accession_number` 기준.
- 시간대: 저장은 UTC, 표시는 KST(`DISPLAY_TIMEZONE`).
- **13F 는 분기 지연 데이터** — UI 에 명시.
- **Form 4 매도는 항상 부정적 신호가 아님** — 거래 코드/설명 함께 표시.
- 10b5-1 / option exercise / RSU 관련 거래는 별도 플래그.
- 모든 상세 테이블에 `source_url` 저장, 계산은 재현 가능하게.
