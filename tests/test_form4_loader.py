"""Form 4 적재(wiring) 테스트. (Phase 2)

정규화 dict 리스트 → DB 적재 경로를 인메모리 SQLite 로 비파괴 검증한다.
- FR-007/FR-023: collector 는 dict 만 반환, 저장은 crud(호출 측) 담당.
- INV-004: accession_number 기준 중복 적재 방지(멱등).
- INV-002: 상세 행에 source_url 보존.
"""

from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from src.db import crud, models
from src.db.database import Base


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()


def _sample_records() -> list[dict]:
    """한 건의 공시(accession) 안에 2개 거래."""
    common = {
        "accession_number": "0001494730-26-000001",
        "issuer_cik": "1318605",
        "issuer_name": "Tesla, Inc.",
        "ticker": "TSLA",
        "insider_cik": "1494730",
        "insider_name": "Doe John",
        "insider_role": "Director, Officer (Chief Financial Officer)",
        "filing_date": dt.date(2026, 5, 16),
        "source_url": "https://example.sec.gov/form4",
    }
    return [
        {
            **common,
            "transaction_date": dt.date(2026, 5, 15),
            "transaction_code": "P",
            "transaction_description": "Common Stock",
            "buy_sell": "BUY",
            "shares": 100.0,
            "price": 200.0,
            "transaction_value": 20000.0,
            "shares_owned_after": 1100.0,
            "ownership_type": "D",
            "is_derivative": False,
            "is_open_market": True,
            "is_planned_trade": False,
            "is_option_exercise": False,
        },
        {
            **common,
            "transaction_date": dt.date(2026, 5, 16),
            "transaction_code": "S",
            "transaction_description": "Common Stock",
            "buy_sell": "SELL",
            "shares": 50.0,
            "price": 250.0,
            "transaction_value": 12500.0,
            "shares_owned_after": 1050.0,
            "ownership_type": "D",
            "is_derivative": False,
            "is_open_market": True,
            "is_planned_trade": True,
            "is_option_exercise": False,
        },
    ]


def test_persist_creates_filing_issuer_insider_and_transactions(db):
    # FR-007, FR-023: get-or-create + 거래 적재
    result = crud.persist_form4_records(db, _sample_records())
    assert result["filings"] == 1
    assert result["transactions"] == 2

    issuer = db.scalar(select(models.IssuerMaster).where(models.IssuerMaster.cik == "1318605"))
    assert issuer is not None and issuer.ticker == "TSLA"

    insider = db.scalar(select(models.InsiderMaster).where(models.InsiderMaster.insider_cik == "1494730"))
    assert insider is not None

    txs = db.scalars(select(models.InsiderTransaction)).all()
    assert len(txs) == 2
    for tx in txs:
        assert tx.ticker == "TSLA"
        assert tx.source_url is not None  # INV-002
        assert tx.filing_id is not None
        assert tx.insider_id == insider.insider_id


def test_persist_is_idempotent_by_accession(db):
    # INV-004: accession_number 기준 중복 적재 방지(멱등)
    crud.persist_form4_records(db, _sample_records())
    result2 = crud.persist_form4_records(db, _sample_records())
    assert result2["filings"] == 0
    assert result2["skipped_filings"] == 1
    assert result2["transactions"] == 0
    # 거래가 중복 생성되지 않음
    assert len(db.scalars(select(models.InsiderTransaction)).all()) == 2
    # 마스터도 중복 생성되지 않음
    assert len(db.scalars(select(models.IssuerMaster)).all()) == 1
    assert len(db.scalars(select(models.InsiderMaster)).all()) == 1
