"""APScheduler 작업 정의 (계획서 7장). 스캐폴드 — Phase 7 에서 구현.

수집 주기:
- Form 4      : 1시간
- 13D/13G     : 1~3시간
- 13F         : 1일 1회 (시즌 중 3시간)
- Aggregation : 수집 후 자동 / 최소 1일 1회

각 job 은 collector → DB 저장 → aggregation 을 호출하며,
실패 시 에러 로그를 남기도록 구현한다.
"""

from __future__ import annotations


def job_form4() -> None:
    """Form 4 수집 작업. TODO(Phase 7)."""
    raise NotImplementedError("job_form4 는 Phase 7 에서 구현 예정입니다.")


def job_13dg() -> None:
    """13D/13G 수집 작업. TODO(Phase 7)."""
    raise NotImplementedError("job_13dg 는 Phase 7 에서 구현 예정입니다.")


def job_13f() -> None:
    """13F 수집 작업. TODO(Phase 7)."""
    raise NotImplementedError("job_13f 는 Phase 7 에서 구현 예정입니다.")


def job_aggregate() -> None:
    """집계/점수 갱신 작업. TODO(Phase 7)."""
    raise NotImplementedError("job_aggregate 는 Phase 7 에서 구현 예정입니다.")


def build_scheduler():
    """APScheduler BackgroundScheduler 를 구성해 반환한다. TODO(Phase 7)."""
    raise NotImplementedError("build_scheduler 는 Phase 7 에서 구현 예정입니다.")
