"""대시보드 데이터 접근 계층. (Dashboard Form4 slice)

페이지(렌더링)와 DB(쿼리)를 분리한다.
- `query_*` : 순수 함수(db 세션 입력 → pandas DataFrame/dict). streamlit 런타임 불필요 → 단위테스트 가능.
- `*_df` / `*_stats` : 페이지용 캐시 래퍼(`@st.cache_data` + SessionLocal).

설계 의도(향후 확장 단일 수용처): 13F/13D/Signal 은 여기에 `query_holdings_13f` 등을
**같은 패턴으로 추가**하면 페이지·컴포넌트는 그대로 재사용된다. 반환을 DataFrame/dict 로
유지하므로 추후 FastAPI(FR-041)가 동일 함수를 재사용할 수 있다.
"""

from __future__ import annotations

from decimal import Decimal

import pandas as pd
import streamlit as st
from sqlalchemy import func, select

from src.db import models
from src.db.database import SessionLocal

# 내부자 거래 표 표준 컬럼(빈 결과에도 동일 스키마 보장)
INSIDER_COLUMNS = [
    "transaction_date",
    "insider_name",
    "transaction_code",
    "buy_sell",
    "shares",
    "price",
    "transaction_value",
    "shares_owned_after",
    "is_open_market",
    "is_option_exercise",
    "is_planned_trade",
    "ownership_type",
    "filing_date",
    "transaction_description",
    "ticker",
    "source_url",
]


def _to_float(value: Decimal | float | int | None) -> float | None:
    """Numeric(Decimal) → float 정규화 (표시/차트용). None 은 그대로."""
    if value is None:
        return None
    return float(value)


def _rows_to_df(rows) -> pd.DataFrame:
    """(InsiderTransaction, insider_name) 행들을 표준 컬럼 DataFrame 으로."""
    records = [
        {
            "transaction_date": tx.transaction_date,
            "insider_name": insider_name,
            "transaction_code": tx.transaction_code,
            "buy_sell": tx.buy_sell,
            "shares": _to_float(tx.shares),
            "price": _to_float(tx.price),
            "transaction_value": _to_float(tx.transaction_value),
            "shares_owned_after": _to_float(tx.shares_owned_after),
            "is_open_market": bool(tx.is_open_market),
            "is_option_exercise": bool(tx.is_option_exercise),
            "is_planned_trade": bool(tx.is_planned_trade),
            "ownership_type": tx.ownership_type,
            "filing_date": tx.filing_date,
            "transaction_description": tx.transaction_description,
            "ticker": tx.ticker,
            "source_url": tx.source_url,
        }
        for tx, insider_name in rows
    ]
    if not records:
        return pd.DataFrame(columns=INSIDER_COLUMNS)
    return pd.DataFrame(records, columns=INSIDER_COLUMNS)


def _apply_insider_filters(
    df: pd.DataFrame,
    *,
    buy_sell: str | None,
    open_market_only: bool,
    exclude_planned: bool,
    exclude_option: bool,
    limit: int,
) -> pd.DataFrame:
    if buy_sell:
        df = df[df["buy_sell"] == buy_sell]
    if open_market_only:
        df = df[df["is_open_market"]]
    if exclude_planned:
        df = df[~df["is_planned_trade"]]
    if exclude_option:
        df = df[~df["is_option_exercise"]]
    return df.head(limit).reset_index(drop=True)


# =========================================================
# 순수 쿼리 함수 (테스트 대상, streamlit 무관)
# =========================================================
def query_insider_transactions(
    db,
    ticker: str,
    *,
    buy_sell: str | None = None,
    open_market_only: bool = False,
    exclude_planned: bool = False,
    exclude_option: bool = False,
    limit: int = 200,
) -> pd.DataFrame:
    """ticker 기준 내부자 거래 DataFrame (insider_name 조인 + 필터). FR-052/FR-013."""
    stmt = (
        select(models.InsiderTransaction, models.InsiderMaster.insider_name)
        .join(
            models.InsiderMaster,
            models.InsiderTransaction.insider_id == models.InsiderMaster.insider_id,
            isouter=True,
        )
        .where(models.InsiderTransaction.ticker == ticker.upper())
        .order_by(models.InsiderTransaction.transaction_date.desc())
    )
    df = _rows_to_df(db.execute(stmt).all())
    return _apply_insider_filters(
        df,
        buy_sell=buy_sell,
        open_market_only=open_market_only,
        exclude_planned=exclude_planned,
        exclude_option=exclude_option,
        limit=limit,
    )


def query_recent_insider_activity(
    db,
    *,
    buy_sell: str | None = None,
    open_market_only: bool = False,
    exclude_planned: bool = False,
    exclude_option: bool = False,
    limit: int = 200,
) -> pd.DataFrame:
    """전체 종목 최근 내부자 거래 DataFrame. (Insider View 용)"""
    stmt = (
        select(models.InsiderTransaction, models.InsiderMaster.insider_name)
        .join(
            models.InsiderMaster,
            models.InsiderTransaction.insider_id == models.InsiderMaster.insider_id,
            isouter=True,
        )
        .order_by(models.InsiderTransaction.transaction_date.desc())
    )
    df = _rows_to_df(db.execute(stmt).all())
    return _apply_insider_filters(
        df,
        buy_sell=buy_sell,
        open_market_only=open_market_only,
        exclude_planned=exclude_planned,
        exclude_option=exclude_option,
        limit=limit,
    )


def query_overview_stats(db) -> dict:
    """전체 적재 현황 요약(Overview 용)."""

    def _count(model, *where) -> int:
        stmt = select(func.count()).select_from(model)
        for w in where:
            stmt = stmt.where(w)
        return db.scalar(stmt) or 0

    tx = models.InsiderTransaction
    return {
        "filings": _count(models.FilingEvent),
        "transactions": _count(tx),
        "issuers": _count(models.IssuerMaster),
        "insiders": _count(models.InsiderMaster),
        "buy_count": _count(tx, tx.buy_sell == "BUY"),
        "sell_count": _count(tx, tx.buy_sell == "SELL"),
        "neutral_count": _count(tx, tx.buy_sell == "NEUTRAL"),
    }


# =========================================================
# 페이지용 캐시 래퍼 (streamlit 런타임)
# =========================================================
@st.cache_data(ttl=60)
def insider_transactions_df(ticker: str, **filters) -> pd.DataFrame:
    with SessionLocal() as db:
        return query_insider_transactions(db, ticker, **filters)


@st.cache_data(ttl=60)
def recent_insider_activity_df(**filters) -> pd.DataFrame:
    with SessionLocal() as db:
        return query_recent_insider_activity(db, **filters)


@st.cache_data(ttl=60)
def overview_stats() -> dict:
    with SessionLocal() as db:
        return query_overview_stats(db)
