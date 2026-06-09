# AGENTS.md — Global Ownership & Insider Flow Dashboard

This file is read by every agent at spawn. 세션 시작 시 `CLAUDE.md`(행동규칙) → 이 파일(프로젝트 정의) → `SPRINT.md`(현재 상태) 순으로 읽는다.
Reference: https://github.com/stel1os/ai-sdd-sop

---

## Project

미국 상장기업의 **Form 4(내부자 거래)**·**13F(기관 보유)**·**13D/13G(대량보유)** 공시를 SEC EDGAR에서
수집·정제·저장하고 사내 대시보드로 시각화하는 모니터링 시스템. 운용부서(펀드매니저·애널리스트·ETF
담당)가 "내부자가 사는가/파는가", "기관 비중 증감", "테마별 수급 강도"에 답하도록 한다.
스택: Python + SQLAlchemy + pydantic-settings + FastAPI + Streamlit + APScheduler, MVP는 SQLite.

**Repo:** (git 미초기화 — 도입 권장)
**Spec:** `./SPEC.md`
**SOP:** https://github.com/stel1os/ai-sdd-sop (v1.3)
**Current version:** v0.1.0

---

## Agent Roles

Five roles. One agent per role per task. Never mix roles.

### Planner — model: Sonnet
- 스프린트 시작 시 실행. 에스컬레이션되면 spec 개정안도 기안.
- `SPEC.md` + 열린 이슈를 읽고 세션 빌드 순서 제안, spec 충돌 플래그.
- 코드/테스트 작성 안 함. spec 개정 **승인은 사용자** 몫.

### Test Designer — model: Opus
- 설계/플랜 승인 후, Developer 시작 전 실행.
- FR/이슈를 읽고 **실패하는 테스트**를 작성·커밋 (구현 코드 아님).
- 모든 assertion은 FR-xxx 또는 INV-xxx를 주석으로 참조한다 (Testing Contract).
- 테스트가 FR에 맞는지 **자가 검증하지 않음** — Spec Reviewer pre-review 몫.

### Developer — model: Sonnet
- 플랜 + 사전리뷰 통과한 테스트를 받아 한 번에 한 태스크씩 테스트 통과까지 구현.
- feature 브랜치에서만 작업, master 직접 커밋 금지. 완료 시 PR(머지는 안 함).
- spec 모호 시 추측 금지 → Spec Amendment Protocol로 에스컬레이션.
- 테스트를 통과시키려고 테스트를 수정하지 않음 — 불일치는 플래그.

### Spec Reviewer — model: Sonnet
- **Pre-review**: 테스트 커밋 후 / Developer 시작 전 — 테스트가 FR을 정확히 포착하는지. ✅/❌.
- **Post-review**: 각 Developer 태스크 후 — 코드를 spec과 line-by-line 대조. ✅/❌(file:line).
- 스타일/구조/네이밍은 코멘트 안 함(Code Reviewer 몫). spec 내용을 정하지 않음.

### Code Reviewer — model: Sonnet
- Spec Reviewer post-review 통과 후에만 실행(병렬·선행 금지).
- 코드 품질·아키텍처·테스트 커버리지. approved / Critical·Important·Minor.

릴리스 스모크 체크는 에이전트 역할이 아니라 **사람 게이트**다 (`SPRINT.md` Release Checklist).

---

## Critical Technical Notes

> ⚠️ **작업 규칙 (반드시 준수):** 실구현은 사용자가 명시적으로 지시("구현해"/"Phase N 진행")하기
> 전까지 하지 않는다. 골격/설계/검증/분석은 OK. 다음 Phase를 임의로 시작하지 말고 **제안만** 한다.
> 대부분의 collector/parser/service/scheduler 함수는 의도적으로
> `NotImplementedError("... Phase N 에서 구현 예정")` 를 던지는 **설계된 스텁**이다 (버그 아님).

### Build / 실행 워크플로 (루트 `ownership_dashboard/` 에서)
```bash
pip install -r requirements.txt              # sqlalchemy/pydantic 기설치, fastapi/streamlit/plotly 미설치
copy .env.example .env                        # SEC_USER_AGENT를 실제 연락처로 변경 (Windows)
python scripts/init_db.py                      # 테이블 생성 + 테마 10건 시드 (idempotent)
streamlit run src/dashboard/app.py
powershell -File scripts/run_dashboard.ps1     # 사내망 공개(192.168.199.121:8501, 무인증, localhost 미개방)
uvicorn src.api.main:app --reload --port 8000  # http://localhost:8000/docs
python scripts/run_form4_collection.py --cik 1318605   # 현재 스텁
python scripts/run_all_jobs.py                          # 스케줄러
```

### Source 레이아웃 (계층형 파이프라인)
데이터 흐름: **Collector → Raw 저장 → Parser/Normalizer → DB → Aggregation/Scoring → API → Dashboard**

- **`config/settings.py`** — pydantic-settings 단일 인스턴스 `settings`. DB URL, SEC UA/rate-limit, 점수 가중치, 타임존 집결. `settings.is_sqlite`로 DB 분기. (INV-007)
- **`src/collectors/`** — `BaseCollector`(추상, raw 보관) → Form4/13F/13DG. 공통 HTTP는 `EdgarClient`(rate-limit+UA 강제, `submissions()`). collector는 dict 반환만, 저장은 호출 측. (FR-005~007)
- **`src/parsers/`** — XML/HTML → 정규화 dict. `form4_parser.TRANSACTION_CODE_MAP`(P/S/A/M/F/G). 순수 함수. (FR-010)
- **`src/db/`** — `database.py`(engine/session/Base/init_db), `models.py`(12테이블), `schemas.py`(Pydantic), `crud.py`(get-or-create, `filing_exists`). (FR-020~023)
- **`src/services/`** — `normalize.py`(동작), `scoring.py`(가중합 동작, 세부 스텁), `aggregation.py`(스텁), `alerts.py`(AlertSink 추상화). (FR-030~036)
- **`src/api/`** — FastAPI 5라우터. `/insider/transactions?ticker=`는 crud 연결. (FR-040~041)
- **`src/dashboard/`** — Streamlit `app.py` + `pages/01~06`. (FR-050~053)
- **`src/scheduler/jobs.py`** — APScheduler. 스텁. (FR-060~061)

### Testing
- `python -m pytest` (전체) / `python -m pytest tests/test_smoke.py -q` (단일).
- 서드파티 미설치 시: `python -m compileall config src scripts tests` 로 문법 검증.
- **Testing Contract:** 모든 테스트 assertion은 `# FR-xxx` 또는 `# INV-xxx`를 참조한다. 스텁 단계 테스트는 `@pytest.mark.skip(reason="... Phase N")`.

### Key invariants (위반 금지 — 상세는 `SPEC.md` §3)
- 금액·주식수 `Numeric` (INV-001) · 모든 상세에 `source_url` (INV-002) · 저장 UTC/표시 KST (INV-003)
- 중복방지 `accession_number` (INV-004) · 루트 절대 import (INV-005) · 스크립트 stdout 이모지 금지 (INV-006)
- **🔴 13F `value` 단위 함정:** 2023-01-03 이후=달러, 이전=천달러 (FR-012)

### 13F 파이프라인 차용처
실구현 시 검증된 기존 파이프라인 차용: `S:\GE\_Team\06_퀀트전략\@데이터관리\sec_13f` (EDGAR 직접 크롤링).
차용: thread-safe 슬롯예약 rate limiter, 네임스페이스 strip XML 파서, accession skip 캐싱, amendment dedup((cik,period) 최신 filing_date).

---

## Git Workflow

> ✅ git 초기화 완료(2026-06-09). **단일 repo = 프로젝트 루트 `ownership_dashboard/` 1개만** 둔다.
> 하위 폴더에서 `git init` 금지(중첩 repo 사고 방지). 기본 브랜치 `main`, 원격 `origin`=GitHub.

- `main` — stable, always releasable (기본 브랜치)
- Feature/fix 브랜치: `feat/<issue-number>-<short-description>`
- Developer PR → Spec Reviewer ✅ → Code Reviewer ✅ → 사람 스모크 ✅ → 사용자 머지
- master 머지마다 버전 bump + GitHub 릴리스 태그
- 커밋: `feat(#N): ...` / `fix(#N): ...` / `chore: ...` / `docs: ...` / `test: ...` / `ci: ...`

---

## Build Order

**Sprint 상태는 루트 `SPRINT.md` 가 단일 진실 원천이다. 매 세션 시작 시 가장 먼저 읽는다.**
Phase 로드맵: `plans/2026-06-08-phase-roadmap.md`. 승인된 설계: `specs/`.
