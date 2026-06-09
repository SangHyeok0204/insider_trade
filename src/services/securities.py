"""CUSIP → ticker 매핑 서비스 (FR-015, INV-008).

설계 원칙:
- 배치 prime(prime_securities): 캐시 미스 CUSIP 만 OpenFIGI 에 일괄 요청.
- resolve_cusip: 단건 조회 (캐시 우선).
- 음성 캐시: 매핑 실패 CUSIP 은 map_status='unmapped', ticker=NULL 로 저장해 재조회 차단.
- mapped_at 은 UTC 로 기록 (INV-003).
- INFOTABLE 에 FIGI 가 있으면 폴백 식별자로 사용 가능 (FR-015).
"""

from __future__ import annotations

import datetime as dt
import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.collectors.openfigi_client import OpenFigiClient
from src.db import models
from src.services.normalize import cusip_to_isin

logger = logging.getLogger(__name__)

# 모듈 수준 기본 클라이언트 (테스트에서 주입 가능)
_default_client: OpenFigiClient | None = None


def _get_client() -> OpenFigiClient:
    global _default_client
    if _default_client is None:
        _default_client = OpenFigiClient()
    return _default_client


# ------------------------------------------------------------------
# 공개 인터페이스
# ------------------------------------------------------------------

def prime_securities(
    db: Session,
    cusips: list[str],
    *,
    figi_fallbacks: dict[str, str] | None = None,
    client: OpenFigiClient | None = None,
) -> None:
    """캐시 미스 CUSIP 을 OpenFIGI 로 일괄 매핑해 DB 에 적재한다 (FR-015).

    이미 캐시된(map_status 있는) CUSIP 은 건너뛴다 — 멱등·중복호출 방지 (INV-008).
    매핑 실패분은 map_status='unmapped', ticker=NULL 로 음성 캐시한다 (FR-015).

    Args:
        db:             SQLAlchemy Session.
        cusips:         처리할 CUSIP 목록.
        figi_fallbacks: {cusip: figi} — INFOTABLE 등에서 사전 파악한 FIGI 폴백 (FR-015).
        client:         테스트 주입용 OpenFigiClient (None 이면 기본 인스턴스 사용).
    """
    if not cusips:
        return

    figi_fallbacks = figi_fallbacks or {}
    figi_client = client or _get_client()

    # 1. 이미 캐시된 CUSIP 제외 (map_status 컬럼이 있으면 캐시됨으로 간주)
    miss_cusips: list[str] = []
    for cusip in cusips:
        existing = db.scalar(
            select(models.SecuritiesMaster).where(
                models.SecuritiesMaster.cusip == cusip
            )
        )
        if existing is not None and existing.map_status is not None:
            logger.debug("캐시 히트 — CUSIP %s (map_status=%s)", cusip, existing.map_status)
            continue
        miss_cusips.append(cusip)

    if not miss_cusips:
        logger.debug("prime_securities: 모든 CUSIP 이 캐시됨, OpenFIGI 호출 없음")
        return

    logger.info("prime_securities: %d 건 OpenFIGI 조회 시작", len(miss_cusips))

    # 2. OpenFIGI 일괄 조회
    mapped = figi_client.map_cusips(miss_cusips)

    now_utc = dt.datetime.now(dt.timezone.utc)

    # 3. 결과 적재
    for cusip in miss_cusips:
        # ISIN 수식 파생 (FR-016)
        try:
            isin = cusip_to_isin(cusip)
        except ValueError:
            isin = None

        if cusip in mapped:
            info = mapped[cusip]
            _upsert_security(
                db,
                cusip=cusip,
                isin=isin,
                ticker=info.get("ticker"),
                figi=info.get("figi"),
                name=info.get("name"),
                exchange=info.get("exchange"),
                security_type=info.get("security_type"),
                market_sector=info.get("market_sector"),
                map_status="mapped",
                map_source="openfigi",
                mapped_at=now_utc,
            )
        else:
            # 매핑 실패 — 음성 캐시 (FR-015, INV-008)
            fallback_figi = figi_fallbacks.get(cusip)
            _upsert_security(
                db,
                cusip=cusip,
                isin=isin,
                ticker=None,           # FR-015: 매핑 실패 시 ticker NULL
                figi=fallback_figi,    # INFOTABLE 폴백 FIGI (있으면)
                map_status="unmapped",
                map_source="openfigi",
                mapped_at=now_utc,
            )
            logger.debug("음성 캐시 적재 — CUSIP %s (unmapped)", cusip)

    db.flush()
    logger.info("prime_securities: %d 건 매핑 완료, %d 건 unmapped", len(mapped), len(miss_cusips) - len(mapped))


def resolve_cusip(
    db: Session,
    cusip: str,
    *,
    client: OpenFigiClient | None = None,
) -> Optional[models.SecuritiesMaster]:
    """단건 CUSIP 조회 (캐시 우선, FR-015).

    캐시 히트 → 즉시 반환.
    캐시 미스 → prime_securities 호출 후 재조회.
    """
    existing = db.scalar(
        select(models.SecuritiesMaster).where(
            models.SecuritiesMaster.cusip == cusip
        )
    )
    if existing is not None and existing.map_status is not None:
        return existing

    # 캐시 미스: 단건 prime
    prime_securities(db, [cusip], client=client)
    db.flush()

    return db.scalar(
        select(models.SecuritiesMaster).where(
            models.SecuritiesMaster.cusip == cusip
        )
    )


# ------------------------------------------------------------------
# 내부 헬퍼
# ------------------------------------------------------------------

def _upsert_security(db: Session, *, cusip: str, **fields) -> models.SecuritiesMaster:
    """cusip 기준으로 행을 찾아 필드를 갱신하거나 새로 생성한다."""
    existing = db.scalar(
        select(models.SecuritiesMaster).where(
            models.SecuritiesMaster.cusip == cusip
        )
    )
    if existing is not None:
        for k, v in fields.items():
            setattr(existing, k, v)
        return existing

    row = models.SecuritiesMaster(cusip=cusip, **fields)
    db.add(row)
    return row
