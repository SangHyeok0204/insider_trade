"""스캐폴드 스모크 테스트.

- 설정/모델 import 가능 여부
- 메모리 SQLite 에 모든 테이블 생성 가능 여부
- 정규화 헬퍼 동작
"""

from __future__ import annotations

from sqlalchemy import create_engine, inspect

from src.db.database import Base
from src.db import models  # noqa: F401  (메타데이터 등록)
from src.services import normalize


def test_metadata_creates_all_tables():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    tables = set(inspect(engine).get_table_names())
    # FR-020: 12테이블 스키마
    expected = {
        "issuer_master",
        "investor_master",
        "insider_master",
        "filing_events",
        "insider_transactions",
        "holdings_13f",
        "holdings_13f_changes",
        "beneficial_ownership_events",
        "stock_signal_daily",
        "theme_master",
        "theme_constituents",
        "theme_signal_daily",
    }
    assert expected.issubset(tables)


def test_normalize_cik():
    # FR-011: CIK/ticker 정규화
    assert normalize.normalize_cik("0001318605") == "1318605"
    assert normalize.pad_cik("1318605") == "0001318605"
    assert normalize.normalize_ticker(" tsla ") == "TSLA"


def test_parse_date():
    # FR-011: 날짜 정규화
    import datetime as dt

    assert normalize.parse_date("2026-06-08") == dt.date(2026, 6, 8)
    assert normalize.parse_date("06/08/2026") == dt.date(2026, 6, 8)
    assert normalize.parse_date("garbage") is None
