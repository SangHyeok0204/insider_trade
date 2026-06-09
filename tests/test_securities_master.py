"""securities_master 테이블 및 get_or_create_security CRUD 테스트.

인메모리 SQLite 로 비파괴 검증한다.
- FR-020: securities_master 테이블 존재 및 컬럼 정의.
- FR-023: get_or_create_security cusip 기준 get-or-create (멱등).
- INV-004: 동일 cusip 2회 호출 시 1행만 생성.
"""

from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import create_engine, inspect, select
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


# --------------------------------------------------------
# FR-020: 테이블 존재 및 컬럼 확인
# --------------------------------------------------------

def test_securities_master_table_exists(db):
    """create_all 후 securities_master 테이블이 존재해야 한다."""  # FR-020
    insp = inspect(db.bind)
    assert "securities_master" in insp.get_table_names()  # FR-020


def test_securities_master_columns(db):
    """securities_master 가 설계 컬럼을 모두 포함해야 한다."""  # FR-020
    insp = inspect(db.bind)
    col_names = {c["name"] for c in insp.get_columns("securities_master")}
    expected = {
        "security_id",
        "cusip",
        "isin",
        "figi",
        "ticker",
        "name",
        "exchange",
        "security_type",
        "market_sector",
        "map_status",
        "map_source",
        "mapped_at",
        "created_at",
        "updated_at",
    }
    assert expected <= col_names  # FR-020


# --------------------------------------------------------
# FR-023: get_or_create_security 기본 동작
# --------------------------------------------------------

def test_get_or_create_security_creates_row(db):
    """cusip 을 처음 전달하면 새 행을 생성해 반환한다."""  # FR-023
    sec = crud.get_or_create_security(
        db,
        cusip="037833100",
        ticker="AAPL",
        name="Apple Inc.",
        map_status="mapped",
        map_source="openfigi",
    )
    db.commit()

    assert sec.security_id is not None  # FR-023
    assert sec.cusip == "037833100"     # FR-023
    assert sec.ticker == "AAPL"


def test_get_or_create_security_idempotent(db):
    """동일 cusip 으로 2회 호출하면 1행만 존재하고 같은 객체를 반환한다."""  # FR-023, INV-004
    sec1 = crud.get_or_create_security(db, cusip="037833100", ticker="AAPL")
    db.commit()
    sec2 = crud.get_or_create_security(db, cusip="037833100", ticker="AAPL")
    db.commit()

    rows = db.scalars(select(models.SecuritiesMaster)).all()
    assert len(rows) == 1              # INV-004: 1행만 생성
    assert sec1.security_id == sec2.security_id  # FR-023: 같은 객체


def test_get_or_create_security_returns_existing_on_second_call(db):
    """2회차 호출은 신규 생성 없이 기존 행을 반환해야 한다."""  # FR-023, INV-004
    crud.get_or_create_security(db, cusip="88160R101", ticker="TSLA", name="Tesla Inc.")
    db.commit()

    sec = crud.get_or_create_security(db, cusip="88160R101")
    assert sec.ticker == "TSLA"        # 기존 값 유지  # INV-004


# --------------------------------------------------------
# FR-020: cusip unique 보장
# --------------------------------------------------------

def test_cusip_unique_constraint(db):
    """동일 cusip 을 직접 두 번 add 하면 unique 위반이 발생해야 한다."""  # FR-020
    from sqlalchemy.exc import IntegrityError

    db.add(models.SecuritiesMaster(cusip="037833100", map_source="openfigi"))
    db.flush()
    db.add(models.SecuritiesMaster(cusip="037833100", map_source="openfigi"))
    with pytest.raises(IntegrityError):  # FR-020: unique index 보장
        db.flush()


# --------------------------------------------------------
# INV-003: mapped_at UTC 저장
# --------------------------------------------------------

def test_mapped_at_nullable_and_utc(db):
    """mapped_at 은 nullable 이며, 전달 시 그대로 저장된다 (UTC, INV-003)."""  # INV-003
    now_utc = dt.datetime(2026, 6, 9, 12, 0, 0, tzinfo=dt.timezone.utc)
    sec = crud.get_or_create_security(
        db,
        cusip="594918104",
        map_status="mapped",
        mapped_at=now_utc,
    )
    db.commit()
    db.refresh(sec)

    assert sec.mapped_at is not None        # INV-003
    # SQLite 는 timezone naive 로 저장하므로 naive 비교
    assert sec.mapped_at.replace(tzinfo=None) == now_utc.replace(tzinfo=None)  # INV-003


def test_mapped_at_default_none(db):
    """mapped_at 미전달 시 NULL 이어야 한다."""  # FR-020
    sec = crud.get_or_create_security(db, cusip="023135106")
    db.commit()
    db.refresh(sec)
    assert sec.mapped_at is None  # FR-020: nullable


# --------------------------------------------------------
# map_source default
# --------------------------------------------------------

def test_map_source_default_openfigi(db):
    """map_source 미전달 시 기본값이 'openfigi' 이어야 한다."""  # INV-008
    sec = crud.get_or_create_security(db, cusip="30303M102")
    db.commit()
    db.refresh(sec)
    assert sec.map_source == "openfigi"  # INV-008
