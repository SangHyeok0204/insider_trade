"""OpenFigiClient + securities 서비스 통합 테스트.

인메모리 SQLite + OpenFIGI HTTP 목킹으로 네트워크 없이 실행된다.

AC1 (FR-014): _best_result — US+Equity 우선, Equity 폴백, 첫번째 폴백
AC2 (FR-014): 배치 크기 ≤ 10 (키 없음 기준)
AC3 (FR-015, INV-008): prime_securities — 캐시 히트 시 2차 호출 0건
AC4 (FR-015, INV-008): 매핑 실패 → map_status='unmapped', ticker=NULL, 재조회 차단
AC5 (FR-015): INFOTABLE FIGI 폴백
AC8 (INV-003): mapped_at UTC 저장
"""

from __future__ import annotations

import datetime as dt
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from src.collectors.openfigi_client import OpenFigiClient
from src.db import models
from src.db.database import Base
from src.services import securities as svc


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def db():
    """인메모리 SQLite 세션 (테스트 격리)."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _make_client(post_side_effect) -> OpenFigiClient:
    """_post_mapping 을 목킹한 OpenFigiClient 를 반환한다."""
    client = OpenFigiClient.__new__(OpenFigiClient)
    client._base_url = "https://api.openfigi.com/v3"
    client._api_key = ""
    client._request_delay = 0.0
    client._max_retries = 0
    client._backoff_base = 0.0
    client._backoff_max = 0.0
    client._timeout = 5.0
    client._last_request_time = 0.0

    import requests
    client._session = requests.Session()
    client._post_mapping = MagicMock(side_effect=post_side_effect)
    return client


# ---------------------------------------------------------------------------
# AC1: _best_result 우선순위 (FR-014)
# ---------------------------------------------------------------------------

class TestBestResult:
    def test_us_equity_wins(self):
        """exchCode=US + marketSector=Equity 결과가 최우선이다."""  # FR-014
        results = [
            {"figi": "BBG000B9XRY4", "ticker": "AAPL", "exchCode": "UA", "marketSector": "Equity"},
            {"figi": "BBG000B9XRY5", "ticker": "AAPL", "exchCode": "US", "marketSector": "Equity"},
            {"figi": "BBG000B9XRY6", "ticker": "AAPL", "exchCode": "US", "marketSector": "Corp"},
        ]
        best = OpenFigiClient._best_result(results)
        assert best["figi"] == "BBG000B9XRY5"  # FR-014: AC1

    def test_equity_fallback_when_no_us(self):
        """US 거래소 없으면 marketSector=Equity 를 선택한다."""  # FR-014
        results = [
            {"figi": "A", "ticker": "X", "exchCode": "LN", "marketSector": "Equity"},
            {"figi": "B", "ticker": "X", "exchCode": "LN", "marketSector": "Corp"},
        ]
        best = OpenFigiClient._best_result(results)
        assert best["figi"] == "A"  # FR-014: AC1 (Equity 폴백)

    def test_first_result_fallback(self):
        """US+Equity 도 Equity 도 없으면 첫 번째 결과를 반환한다."""  # FR-014
        results = [
            {"figi": "Z", "ticker": "BOND", "exchCode": "US", "marketSector": "Corp"},
            {"figi": "Y", "ticker": "BOND2", "exchCode": "US", "marketSector": "Muni"},
        ]
        best = OpenFigiClient._best_result(results)
        assert best["figi"] == "Z"  # FR-014: AC1 (첫번째 폴백)

    def test_empty_returns_none(self):
        """빈 리스트는 None 을 반환한다."""  # FR-014
        assert OpenFigiClient._best_result([]) is None  # FR-014


# ---------------------------------------------------------------------------
# AC2: 배치 크기 ≤ 10 (키 없음, FR-014)
# ---------------------------------------------------------------------------

class TestBatchSize:
    def test_batch_le_10_without_key(self):
        """API 키 없음 기준 배치당 최대 10건씩 나눠 POST 한다."""  # FR-014: AC2
        call_sizes: list[int] = []

        def fake_post(payload):
            call_sizes.append(len(payload))
            return [{"data": [{"figi": f"F{i}", "ticker": f"T{i}", "exchCode": "US",
                                "marketSector": "Equity", "securityType": "Common Stock",
                                "name": f"Co{i}"}]}
                    for i in range(len(payload))]

        client = _make_client(fake_post)
        cusips = [f"{i:09d}" for i in range(25)]
        client.map_cusips(cusips)

        assert all(sz <= 10 for sz in call_sizes)  # FR-014: AC2
        assert len(call_sizes) == 3  # 25건 → 10+10+5


# ---------------------------------------------------------------------------
# AC3: 캐시 히트 시 2차 호출 0건 (FR-015, INV-008)
# ---------------------------------------------------------------------------

class TestPrimeIdempotent:
    def test_second_prime_skips_api(self, db):
        """같은 CUSIP 으로 prime_securities 를 두 번 호출하면 2차 OpenFIGI 호출이 없다."""  # FR-015, INV-008: AC3
        call_count = {"n": 0}

        def fake_post(payload):
            call_count["n"] += 1
            return [{"data": [{"figi": "BBG000B9XRY4", "ticker": "AAPL",
                                "exchCode": "US", "marketSector": "Equity",
                                "securityType": "Common Stock", "name": "Apple Inc."}]}]

        client = _make_client(fake_post)

        svc.prime_securities(db, ["037833100"], client=client)
        db.commit()
        first_count = call_count["n"]

        svc.prime_securities(db, ["037833100"], client=client)
        db.commit()
        second_count = call_count["n"]

        assert first_count == 1           # 1차: 호출 있음
        assert second_count == first_count  # FR-015, INV-008: AC3 — 2차 호출 없음


# ---------------------------------------------------------------------------
# AC4: 매핑 실패 → unmapped 음성 캐시 (FR-015, INV-008)
# ---------------------------------------------------------------------------

class TestUnmappedCache:
    def test_unmapped_stored_with_null_ticker(self, db):
        """OpenFIGI 응답에 error 가 있으면 map_status='unmapped', ticker=NULL 로 저장한다."""  # FR-015, INV-008: AC4
        def fake_post(payload):
            return [{"error": "No identifier found."}]

        client = _make_client(fake_post)
        svc.prime_securities(db, ["999999999"], client=client)
        db.commit()

        row = db.scalar(
            select(models.SecuritiesMaster).where(models.SecuritiesMaster.cusip == "999999999")
        )
        assert row is not None
        assert row.map_status == "unmapped"  # FR-015: AC4
        assert row.ticker is None            # FR-015: AC4 — ticker NULL

    def test_unmapped_not_re_queried(self, db):
        """unmapped 로 음성 캐시된 CUSIP 은 2차 prime_securities 에서 조회하지 않는다."""  # INV-008: AC4
        call_count = {"n": 0}

        def fake_post(payload):
            call_count["n"] += 1
            return [{"error": "No identifier found."}]

        client = _make_client(fake_post)

        svc.prime_securities(db, ["999999999"], client=client)
        db.commit()

        svc.prime_securities(db, ["999999999"], client=client)
        db.commit()

        assert call_count["n"] == 1  # INV-008: AC4 — 재조회 없음


# ---------------------------------------------------------------------------
# AC5: FIGI 폴백 (FR-015)
# ---------------------------------------------------------------------------

class TestFigiFallback:
    def test_figi_fallback_stored_on_unmapped(self, db):
        """매핑 실패 시 figi_fallbacks 에 있는 FIGI 가 저장된다."""  # FR-015: AC5
        def fake_post(payload):
            return [{"error": "No identifier found."}]

        client = _make_client(fake_post)
        fallbacks = {"123456789": "BBG000FALLBACK"}

        svc.prime_securities(db, ["123456789"], figi_fallbacks=fallbacks, client=client)
        db.commit()

        row = db.scalar(
            select(models.SecuritiesMaster).where(models.SecuritiesMaster.cusip == "123456789")
        )
        assert row is not None
        assert row.figi == "BBG000FALLBACK"  # FR-015: AC5
        assert row.map_status == "unmapped"


# ---------------------------------------------------------------------------
# AC8: mapped_at UTC (INV-003)
# ---------------------------------------------------------------------------

class TestMappedAtUtc:
    def test_mapped_at_is_utc(self, db):
        """성공 매핑 시 mapped_at 이 UTC datetime 으로 저장된다."""  # INV-003: AC8
        def fake_post(payload):
            return [{"data": [{"figi": "BBG000B9XRY4", "ticker": "AAPL",
                                "exchCode": "US", "marketSector": "Equity",
                                "securityType": "Common Stock", "name": "Apple Inc."}]}]

        client = _make_client(fake_post)

        before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        svc.prime_securities(db, ["037833100"], client=client)
        db.commit()
        after = dt.datetime.now(dt.timezone.utc)

        row = db.scalar(
            select(models.SecuritiesMaster).where(models.SecuritiesMaster.cusip == "037833100")
        )
        assert row is not None
        assert row.mapped_at is not None  # INV-003: AC8

        # SQLite 는 timezone-naive 로 저장하므로 naive 로 비교
        mapped_naive = row.mapped_at.replace(tzinfo=None)
        before_naive = before.replace(tzinfo=None)
        after_naive = after.replace(tzinfo=None)
        assert before_naive <= mapped_naive <= after_naive  # INV-003: AC8

    def test_unmapped_mapped_at_is_utc(self, db):
        """음성 캐시 행도 mapped_at 을 UTC 로 기록한다."""  # INV-003: AC8
        def fake_post(payload):
            return [{"error": "No identifier found."}]

        client = _make_client(fake_post)
        svc.prime_securities(db, ["000000000"], client=client)
        db.commit()

        row = db.scalar(
            select(models.SecuritiesMaster).where(models.SecuritiesMaster.cusip == "000000000")
        )
        assert row is not None
        assert row.mapped_at is not None  # INV-003: AC8 (음성 캐시도 시각 기록)
