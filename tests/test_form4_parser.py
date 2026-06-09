"""Form 4 파서 테스트. (Phase 2)

fixture XML(`fixtures/form4_sample.xml`)로 거래코드 분류(FR-010)와
플래그(FR-013: 10b5-1/옵션행사/공개시장, 매도≠항상부정)를 검증한다.
순수 함수이므로 네트워크/DB 없이 검증한다.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from src.parsers.form4_parser import TRANSACTION_CODE_MAP, parse_form4

FIXTURE = Path(__file__).parent / "fixtures" / "form4_sample.xml"


@pytest.fixture
def records() -> list[dict]:
    xml_text = FIXTURE.read_text(encoding="utf-8")
    return parse_form4(xml_text, source_url="https://example.sec.gov/form4")


def test_parses_all_transactions(records):
    # FR-010: nonDerivative(3) + derivative(1) = 4 거래
    assert len(records) == 4


def test_issuer_context_normalized(records):
    # FR-010 / FR-011: issuer 메타(ticker/cik) 정규화 + source_url 전파(INV-002)
    for r in records:
        assert r["ticker"] == "TSLA"
        assert r["issuer_cik"] == "1318605"  # normalize_cik (zero-strip)
        assert r["source_url"] == "https://example.sec.gov/form4"


def test_insider_context(records):
    # FR-010: reportingOwner 추출
    r = records[0]
    assert r["insider_name"] == "Doe John"
    assert r["insider_cik"] == "1494730"
    assert "Officer" in r["insider_role"] or "Director" in r["insider_role"]


def test_open_market_buy(records):
    # FR-010, FR-013: 코드 P → 매수/공개시장, 계산 재현(INV-001)
    p = next(r for r in records if r["transaction_code"] == "P")
    assert p["buy_sell"] == "BUY"
    assert p["is_open_market"] is True
    assert p["is_planned_trade"] is False
    assert p["is_option_exercise"] is False
    assert p["is_derivative"] is False
    assert p["shares"] == 100.0
    assert p["price"] == 200.0
    assert p["transaction_value"] == 100.0 * 200.0
    assert p["shares_owned_after"] == 1100.0
    assert p["transaction_date"] == dt.date(2026, 5, 15)
    assert p["ownership_type"] == "D"


def test_planned_sale_not_auto_negative(records):
    # FR-013: 매도(S)가 10b5-1 계획거래로 플래그됨 → 항상 부정신호 아님
    s = next(r for r in records if r["transaction_code"] == "S")
    assert s["buy_sell"] == "SELL"
    assert s["is_open_market"] is True
    assert s["is_planned_trade"] is True  # footnote F1: Rule 10b5-1


def test_tax_withholding_neutral(records):
    # FR-013: 세금원천징수(F)는 공개시장 매도 아님 → NEUTRAL
    f = next(r for r in records if r["transaction_code"] == "F")
    assert f["buy_sell"] == "NEUTRAL"
    assert f["is_open_market"] is False


def test_option_exercise_derivative(records):
    # FR-013: 옵션행사(M)·파생 플래그
    m = next(r for r in records if r["transaction_code"] == "M")
    assert m["is_option_exercise"] is True
    assert m["is_derivative"] is True
    assert m["buy_sell"] == "NEUTRAL"


def test_transaction_code_map_covers_spec_codes():
    # FR-010: TRANSACTION_CODE_MAP 기준표 P/S/A/M/F/G 포함
    for code in ("P", "S", "A", "M", "F", "G"):
        assert code in TRANSACTION_CODE_MAP
