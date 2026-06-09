# Design — MVP 파이프라인 아키텍처

**상태:** ✅ Approved (Phase 1 구현으로 실현됨 — 사후 명문화)
**날짜:** 2026-06-08
**관련 FR:** FR-001, FR-007, FR-020~023, FR-040, FR-050, INV-005, INV-007
**Spec:** `../SPEC.md`

---

## 1. 목표

Collector→Raw→Parser→DB→Aggregation/Scoring→API→Dashboard의 **계층형 단방향 파이프라인**으로,
각 계층이 명확한 입출력 계약을 갖고 한 계층 미구현이 다른 계층 판정을 오염시키지 않게 한다.

## 2. 핵심 설계 결정 (확정)

| 항목 | 결정 | 근거 |
|------|------|------|
| 데이터 원천 | **SEC EDGAR 공식** (FR-001) | 구조화 XML, robots/ToS 무이슈, 13F/13D/G 일원 수집 |
| MVP DB | **SQLite**, 모델은 DB 비종속 (FR-021) | `DATABASE_URL`로 PG 전환, docker-compose에 PG 준비 |
| 대시보드 | **Streamlit** 멀티페이지 (FR-050) | 사내 공유 용이, 향후 React+FastAPI 확장 |
| 설정 | pydantic-settings **단일 `settings`** (INV-007) | DB URL·UA·가중치·타임존 일원화 |
| import | 루트 기준 절대 import (INV-005) | 설치형 패키지 회피, 스크립트는 루트 실행 |

## 3. 계층 계약 (Contracts)

1. **Collector** → `list[dict]` 반환만, raw는 `data/raw/`에 보관. **DB 저장 안 함** (FR-007).
2. **Parser** → 순수 함수, 원본 → 정규화 dict. `TRANSACTION_CODE_MAP` 기준 (FR-010).
3. **DB/crud** → get-or-create 마스터 + `filing_exists`(accession 기준) 중복방지 (FR-023, INV-004).
4. **Aggregation/Scoring** → DB 읽고 signal/score 테이블 산출 (FR-030~036).
5. **API** → crud 조회를 HTTP로 노출 (FR-040~041).
6. **Dashboard** → API/crud 조회를 시각화, 도메인 함정 명시 (FR-053).

## 4. 대안 및 기각 사유

- **서드파티(secform4.com) 수집** → robots/ToS 리스크 + 비구조화 → 기각, EDGAR 채택.
- **처음부터 PostgreSQL** → MVP 운영 부담 → SQLite + DB 비종속 모델로 전환 경로만 확보.
- **React+FastAPI 풀스택 UI** → 사내 MVP에 과함 → Streamlit, 확장 여지만 남김.

## 5. ADR 요약

- **Decision:** 계층형 단방향 파이프라인 + SQLite MVP + Streamlit + 단일 settings.
- **Consequences:** 각 계층 독립 검증 가능, DB/UI 전환 경로 확보. 단 계층 간 계약 위반(예: collector가 직접 저장) 시 설계 붕괴 → 리뷰에서 차단.
- **Follow-ups:** Phase 2~8 실구현, AI 이상탐지(FR-070)는 별도 설계 승인 필요.
