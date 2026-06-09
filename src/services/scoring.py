"""Ownership Signal 점수화 로직 (계획서 9장).

상태: 스캐폴드. Final Score 합산 골격과 가중치만 구현.
세부 점수 함수는 Phase 5 에서 실데이터 기반으로 구현한다.

가중치는 config(settings) 에서 관리해 재현 가능/조정 가능하게 한다.
"""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import settings


@dataclass
class ScoreComponents:
    """종목 단위 점수 구성요소."""

    insider_signal: float = 0.0
    institutional_accumulation: float = 0.0
    beneficial_ownership: float = 0.0


def insider_signal_score(*args, **kwargs) -> float:
    """9.1 Insider Signal Score.

    초기 간단 버전:
        open_market_buy_value_30d 점수 - open_market_sell_value_30d 점수
        + insider_buy_count 점수 + CEO/CFO 가중치
    TODO(Phase 5): 실데이터 기반 구현.
    """
    raise NotImplementedError("insider_signal_score 는 Phase 5 에서 구현 예정입니다.")


def institutional_accumulation_score(*args, **kwargs) -> float:
    """9.2 Institutional Accumulation Score (13F 기반).

    초기 간단 버전:
        신규편입 수 + 비중증가 수 - 전량매도 수 - 비중감소 수
    TODO(Phase 5).
    """
    raise NotImplementedError(
        "institutional_accumulation_score 는 Phase 5 에서 구현 예정입니다."
    )


def beneficial_ownership_event_score(*args, **kwargs) -> float:
    """9.3 Beneficial Ownership Event Score (13D/13G 기반). TODO(Phase 5)."""
    raise NotImplementedError(
        "beneficial_ownership_event_score 는 Phase 5 에서 구현 예정입니다."
    )


def final_ownership_score(components: ScoreComponents) -> float:
    """9.4 Final Ownership Event Score.

    config 가중치로 세 구성요소를 가중합한다 (조정 가능).
    """
    return (
        settings.weight_insider * components.insider_signal
        + settings.weight_institutional * components.institutional_accumulation
        + settings.weight_beneficial * components.beneficial_ownership
    )
