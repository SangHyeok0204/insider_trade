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


# --------------------------------------------------------
# Security (FR-023)
# --------------------------------------------------------
def get_or_create_security(
    db: Session,
    *,
    cusip: str,
    **fields,
) -> models.SecuritiesMaster:
    """cusip 자연키 기준으로 security 를 찾고 없으면 생성한다 (FR-023, INV-004).

    get_or_create_issuer 패턴과 동일: cusip 조회 → 존재하면 반환, 없으면 생성·flush·반환.
    """
    existing = db.scalar(
        select(models.SecuritiesMaster).where(models.SecuritiesMaster.cusip == cusip)
    )
    if existing:
        return existing

    security = models.SecuritiesMaster(cusip=cusip, **fields)
    db.add(security)
    db.flush()
    return security


# --------------------------------------------------------
# Insider
# --------------------------------------------------------
def get_or_create_insider(
    db: Session,
    *,
    insider_cik: str | None = None,
    insider_name: str | None = None,
    issuer_id: int | None = None,
    role: str | None = None,
    **extra,
) -> models.InsiderMaster:
    """insider_cik(우선) 또는 (insider_name, issuer_id) 기준 get-or-create."""
    stmt = None
    if insider_cik:
        stmt = select(models.InsiderMaster).where(
            models.InsiderMaster.insider_cik == insider_cik
        )
    elif insider_name:
        stmt = select(models.InsiderMaster).where(
            models.InsiderMaster.insider_name == insider_name,
            models.InsiderMaster.issuer_id == issuer_id,
        )

    if stmt is not None:
        existing = db.scalar(stmt)
        if existing:
            return existing

    insider = models.InsiderMaster(
        insider_cik=insider_cik,
        insider_name=insider_name,
        issuer_id=issuer_id,
        role=role,
        **extra,
    )
    db.add(insider)
    db.flush()
    return insider


# --------------------------------------------------------
# Form 4 적재 (wiring) — collector 가 반환한 dict 리스트를 DB 에 적재
# --------------------------------------------------------
def persist_form4_records(db: Session, records: Sequence[dict]) -> dict:
    """Form 4 정규화 dict 리스트를 filing_events + insider_transactions 에 적재한다.

    - 같은 accession_number 의 거래들을 하나의 FilingEvent 로 묶는다.
    - 이미 적재된 accession 은 건너뛴다 (INV-004 멱등/중복방지).
    - 마스터(issuer/insider)는 get-or-create (FR-023).

    Returns:
        {"filings": 신규공시수, "skipped_filings": 중복스킵수, "transactions": 신규거래수}
    """
    result = {"filings": 0, "skipped_filings": 0, "transactions": 0}

    # accession 단위 그룹핑 (입력 순서 보존)
    groups: dict[str | None, list[dict]] = {}
    for rec in records:
        groups.setdefault(rec.get("accession_number"), []).append(rec)

    for accession, recs in groups.items():
        if accession and filing_exists(db, accession):
            result["skipped_filings"] += 1
            continue

        first = recs[0]
        issuer = get_or_create_issuer(
            db,
            cik=first.get("issuer_cik"),
            ticker=first.get("ticker"),
            company_name=first.get("issuer_name"),
        )
        insider = get_or_create_insider(
            db,
            insider_cik=first.get("insider_cik"),
            insider_name=first.get("insider_name"),
            issuer_id=issuer.issuer_id,
            role=first.get("insider_role"),
        )

        filing = models.FilingEvent(
            source="EDGAR",
            form_type="FORM_4",
            filing_date=first.get("filing_date"),
            accession_number=accession,
            issuer_id=issuer.issuer_id,
            insider_id=insider.insider_id,
            source_url=first.get("source_url"),
            parsed_status="ok",
        )
        db.add(filing)
        db.flush()
        result["filings"] += 1

        for rec in recs:
            db.add(
                models.InsiderTransaction(
                    filing_id=filing.filing_id,
                    issuer_id=issuer.issuer_id,
                    insider_id=insider.insider_id,
                    ticker=rec.get("ticker"),
                    transaction_date=rec.get("transaction_date"),
                    filing_date=rec.get("filing_date"),
                    transaction_code=rec.get("transaction_code"),
                    transaction_description=rec.get("transaction_description"),
                    buy_sell=rec.get("buy_sell"),
                    shares=rec.get("shares"),
                    price=rec.get("price"),
                    transaction_value=rec.get("transaction_value"),
                    shares_owned_after=rec.get("shares_owned_after"),
                    ownership_type=rec.get("ownership_type"),
                    is_derivative=bool(rec.get("is_derivative", False)),
                    is_planned_trade=bool(rec.get("is_planned_trade", False)),
                    is_option_exercise=bool(rec.get("is_option_exercise", False)),
                    is_open_market=bool(rec.get("is_open_market", False)),
                    source_url=rec.get("source_url"),
                )
            )
            result["transactions"] += 1

    db.commit()
    return result
