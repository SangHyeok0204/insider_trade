# Plan — Phase 로드맵 (빌드 순서)

**상태:** Phase 1 완료. Phase 2~8 **사용자 승인 시 순차 진행** (임의 선행 금지).
**날짜:** 2026-06-08
**Spec:** `../SPEC.md` · **Design:** `../specs/2026-06-08-mvp-pipeline-design.md`

> 각 Phase는 독립 스프린트다. 착수 전 `SPRINT.md` 게이트를 연다:
> Planner → Design 승인 → Plan 승인 → Test Designer(실패 테스트, FR 참조) → Spec Reviewer pre →
> Developer → 태스크별 Spec/Code Review → 버전 bump → PR → 사람 스모크 → 머지/태그.

| Phase | 산출물 | 관련 FR | 주요 태스크 | 상태 |
|---|---|---|---|---|
| 1 | 골격/DB/빈 대시보드 | FR-020~023, 040, 050~051, INV-* | 스키마·init_db·EdgarClient·정규화·스코어 가중합 | ✅ 완료 |
| 2 | Form 4 수집기+파서 | FR-002, 005~007, 010, 013 | Form4Collector / form4_parser(TRANSACTION_CODE_MAP) / 적재 wiring | ⬜ 승인 대기 |
| 3 | 13F 수집기+보유변화 | FR-003, 012, 034 | ThirteenFCollector / 단위정규화(2023-01-03) / holdings_13f_changes 집계 | ⬜ |
| 4 | 13D/13G 수집기+이벤트 | FR-004 | ThirteenDGCollector / beneficial_ownership_events | ⬜ |
| 5 | Aggregation & Scoring | FR-031~033, 035~036 | 세부 점수 / stock·theme signal | ⬜ |
| 6 | 대시보드 6화면 | FR-041, 051~053 | components(tables/charts/filters) / 페이지 wiring / 도메인 함정 표기 | ⬜ |
| 7 | APScheduler | FR-060~061 | build_scheduler / 상시가동·멱등·실패복구 | ⬜ |
| 8 | Docker 호스팅 | NFR-003 | docker-compose(PG 전환 포함) | ⬜ |
| 신규 | AI 이상탐지 | FR-070 (DRAFT) | **별도 설계 승인 선행 필수** — deep-interview 권장 | ⛔ 미승인 |

## Phase 2 상세 (다음 스프린트 후보)

1. **Form4Collector** — `BaseCollector` 상속, `EdgarClient.submissions(cik)` 경유, raw를 `data/raw/form4/`에 보관, 정규화 dict 리스트 반환(저장 안 함). 기준 CIK Tesla 1318605. (FR-002, 005~007)
2. **form4_parser** — 원본 XML → dict, `TRANSACTION_CODE_MAP`(P/S/A/M/F/G), `is_planned_trade`/`is_option_exercise`/`is_open_market` 플래그. 순수 함수. (FR-010, 013)
3. **적재 wiring** — scripts/service에서 crud get-or-create + `filing_exists`(accession) 중복방지로 DB 적재. (FR-007, 023, INV-004)
4. **차용** — `S:\GE\_Team\06_퀀트전략\@데이터관리\sec_13f`의 NS-strip 파서·rate limiter·accession 캐싱 참조.

**선행 테스트(Test Designer):** `test_form4_parser.py`의 skip 해제 → 실제 XML 샘플로 코드 분류·플래그 검증(`# FR-010`, `# FR-013`).
