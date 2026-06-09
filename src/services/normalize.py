"""정규화 / 표준화 유틸.

ticker, CIK, CUSIP, 회사명, 기관명, 날짜, 금액 단위, 매수/매도 방향을 통일한다.
스캐폴드 단계에서 가벼운 표준화 헬퍼만 제공하고, 파서 구현 시 확장한다.
"""

from __future__ import annotations

import datetime as dt


def normalize_cik(cik: str | int | None) -> str | None:
    """CIK 를 앞자리 0 제거한 문자열로 표준화한다 (예: '0001318605' → '1318605')."""
    if cik is None:
        return None
    s = str(cik).strip().lstrip("0")
    return s or "0"


def pad_cik(cik: str | int | None) -> str | None:
    """EDGAR 경로용 10자리 zero-padded CIK ('1318605' → '0001318605')."""
    if cik is None:
        return None
    return str(cik).strip().zfill(10)


def normalize_ticker(ticker: str | None) -> str | None:
    """ticker 를 대문자/공백 제거로 표준화한다."""
    if not ticker:
        return None
    return ticker.strip().upper()


def normalize_cusip(cusip: str | None) -> str | None:
    if not cusip:
        return None
    return cusip.strip().upper()


def parse_date(value: str | None) -> dt.date | None:
    """다양한 형식의 날짜 문자열을 date 로 변환한다 (실패 시 None)."""
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y%m%d", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None
