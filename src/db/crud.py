"""CRUD 헬퍼 함수.

스캐폴드 단계에서는 마스터 테이블 upsert 헬퍼와 기본 조회만 제공한다.
수집기/대시보드 구현 단계에서 도메인별 함수를 확장한다.

중복 저장 방지(계획서 13장)를 위해 마스터는 자연키(cik 등) 기준 get-or-create 한다.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db import models


# --------------------------------------------------------
# Issuer
# --------------------------------------------------------
def get_or_create_issuer(
    db: Session,
    *,
    cik: str | None = None,
    ticker: str | None = None,
    company_name: str | None = None,
    **extra,
) -> models.IssuerMaster:
    """cik(우선) 또는 ticker 기준으로 issuer 를 찾고 없으면 생성한다."""
    stmt = None
    if cik:
        stmt = select(models.IssuerMaster).where(models.IssuerMaster.cik == cik)
    elif ticker:
        stmt = select(models.IssuerMaster).where(models.IssuerMaster.ticker == ticker)

    if stmt is not None:
        existing = db.scalar(stmt)
        if existing:
            return existing

    issuer = models.IssuerMaster(
        cik=cik, ticker=ticker, company_name=company_name, **extra
    )
    db.add(issuer)
    db.flush()
    return issuer


# --------------------------------------------------------
# Investor
# --------------------------------------------------------
def get_or_create_investor(
    db: Session, *, investor_cik: str | None = None, investor_name: str | None = None, **extra
) -> models.InvestorMaster:
    """investor_cik(우선) 또는 investor_name 기준 get-or-create."""
    stmt = None
    if investor_cik:
        stmt = select(models.InvestorMaster).where(
            models.InvestorMaster.investor_cik == investor_cik
        )
    elif investor_name:
        stmt = select(models.InvestorMaster).where(
            models.InvestorMaster.investor_name == investor_name
        )

    if stmt is not None:
        existing = db.scalar(stmt)
        if existing:
            return existing

    investor = models.InvestorMaster(
        investor_cik=investor_cik, investor_name=investor_name, **extra
    )
    db.add(investor)
    db.flush()
    return investor


# --------------------------------------------------------
# Filing (중복 방지 핵심)
# --------------------------------------------------------
def filing_exists(db: Session, accession_number: str) -> bool:
    """accession_number 기준 이미 적재된 공시인지 확인 (중복 수집 방지)."""
    stmt = select(models.FilingEvent.filing_id).where(
        models.FilingEvent.accession_number == accession_number
    )
    return db.scalar(stmt) is not None


# --------------------------------------------------------
# 조회 (대시보드용)
# --------------------------------------------------------
def list_insider_transactions_by_ticker(
    db: Session, ticker: str, limit: int = 200
) -> Sequence[models.InsiderTransaction]:
    """ticker 기준 최근 내부자 거래 조회 (Form4 MVP 화면용)."""
    stmt = (
        select(models.InsiderTransaction)
        .where(models.InsiderTransaction.ticker == ticker.upper())
        .order_by(models.InsiderTransaction.transaction_date.desc())
        .limit(limit)
    )
    return db.scalars(stmt).all()
