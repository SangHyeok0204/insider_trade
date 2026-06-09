"""알림 기능 (계획서 10장).

상태: 스캐폴드. MVP4 에서 대시보드 내 알림 로그로 먼저 구현.
향후 Teams / Slack Webhook 으로 확장 가능하도록 sink 를 추상화한다.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Alert:
    """알림 한 건."""

    ticker: str
    event: str          # 예: "Insider Open Market Buy"
    detail: str         # 예: "CFO, $2.1m"
    signal: str         # Positive / Negative / Neutral
    date: str


class AlertSink(ABC):
    """알림 전송 대상 추상화 (로그 / Slack / Teams 등)."""

    @abstractmethod
    def send(self, alert: Alert) -> None: ...


class LogAlertSink(AlertSink):
    """MVP: 대시보드 조회용 로그 저장 sink (DB/파일).

    TODO(MVP4): 알림 로그 테이블 또는 파일에 기록.
    """

    def send(self, alert: Alert) -> None:
        raise NotImplementedError("LogAlertSink.send 는 MVP4 에서 구현 예정입니다.")
