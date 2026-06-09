"""Pydantic 스키마 (API 입출력 / 직렬화용).

스캐폴드 단계에서는 핵심 엔티티의 읽기 스키마만 정의한다.
수집기/API 구현 단계에서 입력(create) 스키마와 필드를 확장한다.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class _ORMBase(BaseModel):
    """ORM 객체에서 직접 직렬화 가능하도록 from_attributes 활성화."""

    model_config = ConfigDict(from_attributes=True)


class IssuerOut(_ORMBase):
    issuer_id: int
    ticker: str | None = None
    cik: str | None = None
    company_name: str | None = None
    sector: str | None = None
    theme: str | None = None


class InvestorOut(_ORMBase):
    investor_id: int
    investor_name: str | None = None
    investor_cik: str | None = None
    investor_type: str | None = None


class InsiderTransactionOut(_ORMBase):
    transaction_id: int
    ticker: str | None = None
    transaction_date: dt.date | None = None
    filing_date: dt.date | None = None
    transaction_code: str | None = None
    transaction_description: str | None = None
    buy_sell: str | None = None
    shares: Decimal | None = None
    price: Decimal | None = None
    transaction_value: Decimal | None = None
    shares_owned_after: Decimal | None = None
    is_open_market: bool | None = None
    is_planned_trade: bool | None = None
    is_option_exercise: bool | None = None
    source_url: str | None = None


class BeneficialOwnershipEventOut(_ORMBase):
    event_id: int
    form_type: str | None = None
    ticker: str | None = None
    filing_date: dt.date | None = None
    ownership_percent: Decimal | None = None
    ownership_change_percent_point: Decimal | None = None
    activist_flag: bool | None = None
    source_url: str | None = None
