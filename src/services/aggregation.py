"""집계 / 분석 테이블 생성 (계획서 3장 5단계, 5장 Phase 5).

상태: 스캐폴드. Phase 3~5 에서 구현.

담당 작업:
- 13F 분기 변화 계산 → holdings_13f_changes
- 종목별 내부자 순매수(30d/90d) 집계
- 종목별/테마별 일간 signal 요약 → stock_signal_daily, theme_signal_daily
"""

from __future__ import annotations

from sqlalchemy.orm import Session


def compute_13f_changes(db: Session, *, investor_cik: str | None = None) -> int:
    """직전 분기 대비 13F 보유 변화를 계산해 holdings_13f_changes 에 적재한다.

    Returns: 생성/갱신된 row 수.
    TODO(Phase 3).
    """
    raise NotImplementedError("compute_13f_changes 는 Phase 3 에서 구현 예정입니다.")


def build_stock_signal_daily(db: Session, *, as_of=None) -> int:
    """종목별 일간 signal 요약을 생성한다 (stock_signal_daily). TODO(Phase 5)."""
    raise NotImplementedError(
        "build_stock_signal_daily 는 Phase 5 에서 구현 예정입니다."
    )


def build_theme_signal_daily(db: Session, *, as_of=None) -> int:
    """테마별 일간 수급 점수를 생성한다 (theme_signal_daily). TODO(Phase 5)."""
    raise NotImplementedError(
        "build_theme_signal_daily 는 Phase 5 에서 구현 예정입니다."
    )
