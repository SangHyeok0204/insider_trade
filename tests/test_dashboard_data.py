"""대시보드 데이터 접근 계층 테스트. (Dashboard Form4 slice)

`src/dashboard/data.py` 의 순수 쿼리 함수를 인메모리 DB 로 검증한다.
렌더링(streamlit)과 분리된 계층이므로 네트워크/런타임 없이 테스트 가능.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.dashboard import data
from src.db import crud
from src.db.database import Base


def _records() -> list[dict]:
    """한 공시 안에 3거래: P(매수,공개시장) / S(매도,10b5-1,공개시장) / M(옵션행사,NEUTRAL)."""
    common = {
        "accession_number": "0001494730-26-000009",
        "issuer_cik": "1318605",
        "issuer_name": "Tesla, Inc.",
        "ticker": "TSLA",
        "insider_cik": "1494730",
        "insider_name": "Doe John",
        "insider_role": "Officer (CFO)",
        "filing_date": dt.date(2026, 5, 16),
        "source_url": "https://example.sec.gov/form4",
    }
    return [
        {**common, "transaction_date": dt.date(2026, 5, 15), "transaction_code": "P",
         "buy_sell": "BUY", "shares": 100.0, "price": 200.0, "transaction_value": 20000.0,
         "shares_owned_after": 1100.0, "ownership_type": "D", "is_derivative": False,
         "is_open_market": True, "is_planned_trade": False, "is_option_exercise": False,
         "transaction_description": "Common Stock"},
        {**common, "transaction_date": dt.date(2026, 5, 16), "transaction_code": "S",
         "buy_sell": "SELL", "shares": 50.0, "price": 250.0, "transaction_value": 12500.0,
         "shares_owned_after": 1050.0, "ownership_type": "D", "is_derivative": False,
         "is_open_market": True, "is_planned_trade": True, "is_option_exercise": False,
         "transaction_description": "Common Stock | 10b5-1"},
        {**common, "transaction_date": dt.date(2026, 5, 18), "transaction_code": "M",
         "buy_sell": "NEUTRAL", "shares": 30.0, "price": 0.0, "transaction_value": 0.0,
         "shares_owned_after": 1130.0, "ownership_type": "D", "is_derivative": True,
         "is_open_market": False, "is_planned_trade": False, "is_option_exercise": True,
         "transaction_description": "Stock Option"},
    ]


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    crud.persist_form4_records(session, _records())
    try:
        yield session
    finally:
        session.close()


def test_insider_transactions_df_basic(db):
    # FR-052: ticker 기준 거래 조회 → DataFrame
    df = data.query_insider_transactions(db, "TSLA")
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 3
    for col in ("transaction_date", "transaction_code", "buy_sell", "shares",
                "is_planned_trade", "is_option_exercise", "insider_name", "source_url"):
        assert col in df.columns
    # 정규화: Numeric(Decimal) → float
    assert df["shares"].dtype.kind == "f"
    assert df.iloc[0]["insider_name"] == "Doe John"


def test_filter_buy_sell(db):
    df = data.query_insider_transactions(db, "TSLA", buy_sell="SELL")
    assert len(df) == 1
    assert set(df["buy_sell"]) == {"SELL"}


def test_filter_open_market_only_excludes_option(db):
    # FR-013: 옵션행사(M)는 공개시장 아님 → 제외
    df = data.query_insider_transactions(db, "TSLA", open_market_only=True)
    assert len(df) == 2
    assert set(df["transaction_code"]) == {"P", "S"}


def test_filter_exclude_planned_and_option(db):
    # FR-013: 10b5-1 계획매도 + 옵션행사 제외 → 순수 공개시장 거래만(P)
    df = data.query_insider_transactions(
        db, "TSLA", exclude_planned=True, exclude_option=True
    )
    assert set(df["transaction_code"]) == {"P"}


def test_overview_stats(db):
    s = data.query_overview_stats(db)
    assert s["filings"] == 1
    assert s["transactions"] == 3
    assert s["issuers"] == 1
    assert s["buy_count"] == 1
    assert s["sell_count"] == 1


def test_recent_insider_activity_has_ticker_column(db):
    df = data.query_recent_insider_activity(db, limit=10)
    assert "ticker" in df.columns
    assert len(df) == 3
