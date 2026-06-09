"""SQLAlchemy ORM 모델 정의.

계획서 6장 DB 테이블 설계를 그대로 구현한다.
DB 비종속을 위해 표준 타입만 사용한다 (JSON 은 SQLite/PostgreSQL 모두 지원).

금액/주식수는 부동소수 오차를 피하기 위해 Numeric 을 사용한다.
모든 테이블은 created_at(필요 시 updated_at)과 source_url(원장/상세 테이블) 을 가진다.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base

# 공통 Numeric 정밀도
MONEY = Numeric(28, 2)      # 금액 (USD)
SHARES = Numeric(28, 4)     # 주식수 (분수 가능)
PERCENT = Numeric(9, 4)     # 비율(%) / 비중
PRICE = Numeric(20, 6)      # 단가


class TimestampMixin:
    """created_at / updated_at 공통 컬럼."""

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


# =========================================================
# 6.1 issuer_master — 미국 상장기업 마스터
# =========================================================
class IssuerMaster(TimestampMixin, Base):
    __tablename__ = "issuer_master"

    issuer_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    cik: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    cusip: Mapped[str | None] = mapped_column(String(12), index=True)
    isin: Mapped[str | None] = mapped_column(String(12))
    company_name: Mapped[str | None] = mapped_column(String(255), index=True)
    exchange: Mapped[str | None] = mapped_column(String(50))
    sector: Mapped[str | None] = mapped_column(String(100))
    industry: Mapped[str | None] = mapped_column(String(100))
    theme: Mapped[str | None] = mapped_column(String(100))
    country: Mapped[str | None] = mapped_column(String(50))


# =========================================================
# 6.2 investor_master — 기관투자자 / 대량보유자 마스터
# =========================================================
class InvestorMaster(TimestampMixin, Base):
    __tablename__ = "investor_master"

    investor_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    investor_name: Mapped[str | None] = mapped_column(String(255), index=True)
    investor_cik: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    investor_type: Mapped[str | None] = mapped_column(String(50))  # hedge fund, asset manager, ...
    country: Mapped[str | None] = mapped_column(String(50))
    aliases: Mapped[list | None] = mapped_column(JSON)  # 별칭 목록 (SQLite/PostgreSQL 공통 JSON)


# =========================================================
# 6.3 insider_master — 내부자 마스터
# =========================================================
class InsiderMaster(TimestampMixin, Base):
    __tablename__ = "insider_master"

    insider_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    insider_name: Mapped[str | None] = mapped_column(String(255), index=True)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    role: Mapped[str | None] = mapped_column(String(100))           # CEO, CFO, Director ...
    relationship_desc: Mapped[str | None] = mapped_column("relationship", String(255))
    # SEC CIK of the reporting person (있을 경우 중복 방지에 유용)
    insider_cik: Mapped[str | None] = mapped_column(String(20), index=True)


# =========================================================
# 6.4 filing_events — 모든 공시 이벤트 원장
# =========================================================
class FilingEvent(TimestampMixin, Base):
    __tablename__ = "filing_events"
    __table_args__ = (
        UniqueConstraint("accession_number", name="uq_filing_accession"),
    )

    filing_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str | None] = mapped_column(String(50))          # EDGAR, secform4, ...
    form_type: Mapped[str | None] = mapped_column(String(20), index=True)  # FORM_4, 13F, 13D ...
    filing_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    accepted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    report_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    accession_number: Mapped[str | None] = mapped_column(String(40), index=True)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    investor_id: Mapped[int | None] = mapped_column(ForeignKey("investor_master.investor_id"), index=True)
    insider_id: Mapped[int | None] = mapped_column(ForeignKey("insider_master.insider_id"), index=True)
    source_url: Mapped[str | None] = mapped_column(Text)
    raw_file_path: Mapped[str | None] = mapped_column(Text)
    parsed_status: Mapped[str | None] = mapped_column(String(20), default="pending")  # pending/ok/error


# =========================================================
# 6.5 insider_transactions — Form 4 내부자 거래 상세
# =========================================================
class InsiderTransaction(TimestampMixin, Base):
    __tablename__ = "insider_transactions"

    transaction_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filing_id: Mapped[int | None] = mapped_column(ForeignKey("filing_events.filing_id"), index=True)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    insider_id: Mapped[int | None] = mapped_column(ForeignKey("insider_master.insider_id"), index=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    transaction_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    filing_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    transaction_code: Mapped[str | None] = mapped_column(String(10))   # P, S, A, M, F, G ...
    transaction_description: Mapped[str | None] = mapped_column(Text)  # raw_description 포함
    buy_sell: Mapped[str | None] = mapped_column(String(10))           # BUY / SELL / NEUTRAL
    shares: Mapped[float | None] = mapped_column(SHARES)
    price: Mapped[float | None] = mapped_column(PRICE)
    transaction_value: Mapped[float | None] = mapped_column(MONEY)
    shares_owned_after: Mapped[float | None] = mapped_column(SHARES)
    ownership_type: Mapped[str | None] = mapped_column(String(20))     # D(direct) / I(indirect)
    is_derivative: Mapped[bool | None] = mapped_column(Boolean, default=False)
    is_planned_trade: Mapped[bool | None] = mapped_column(Boolean, default=False)   # 10b5-1
    is_option_exercise: Mapped[bool | None] = mapped_column(Boolean, default=False)
    is_open_market: Mapped[bool | None] = mapped_column(Boolean, default=False)
    source_url: Mapped[str | None] = mapped_column(Text)


# =========================================================
# 6.6 holdings_13f — 13F 기관 보유 상세
# =========================================================
class Holding13F(TimestampMixin, Base):
    __tablename__ = "holdings_13f"

    holding_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filing_id: Mapped[int | None] = mapped_column(ForeignKey("filing_events.filing_id"), index=True)
    investor_id: Mapped[int | None] = mapped_column(ForeignKey("investor_master.investor_id"), index=True)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    report_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    filing_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    cusip: Mapped[str | None] = mapped_column(String(12), index=True)
    company_name: Mapped[str | None] = mapped_column(String(255))
    shares: Mapped[float | None] = mapped_column(SHARES)
    market_value: Mapped[float | None] = mapped_column(MONEY)
    portfolio_weight: Mapped[float | None] = mapped_column(PERCENT)
    put_call: Mapped[str | None] = mapped_column(String(10))
    investment_discretion: Mapped[str | None] = mapped_column(String(20))
    voting_authority: Mapped[str | None] = mapped_column(String(50))
    source_url: Mapped[str | None] = mapped_column(Text)


# =========================================================
# 6.7 holdings_13f_changes — 13F 분기별 변화
# =========================================================
class Holding13FChange(TimestampMixin, Base):
    __tablename__ = "holdings_13f_changes"

    change_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    investor_id: Mapped[int | None] = mapped_column(ForeignKey("investor_master.investor_id"), index=True)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    current_report_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    previous_report_date: Mapped[dt.date | None] = mapped_column(Date)
    current_shares: Mapped[float | None] = mapped_column(SHARES)
    previous_shares: Mapped[float | None] = mapped_column(SHARES)
    shares_change: Mapped[float | None] = mapped_column(SHARES)
    shares_change_pct: Mapped[float | None] = mapped_column(PERCENT)
    current_market_value: Mapped[float | None] = mapped_column(MONEY)
    previous_market_value: Mapped[float | None] = mapped_column(MONEY)
    market_value_change: Mapped[float | None] = mapped_column(MONEY)
    current_weight: Mapped[float | None] = mapped_column(PERCENT)
    previous_weight: Mapped[float | None] = mapped_column(PERCENT)
    weight_change: Mapped[float | None] = mapped_column(PERCENT)
    is_new_position: Mapped[bool | None] = mapped_column(Boolean, default=False)
    is_sold_out: Mapped[bool | None] = mapped_column(Boolean, default=False)
    is_increased: Mapped[bool | None] = mapped_column(Boolean, default=False)
    is_decreased: Mapped[bool | None] = mapped_column(Boolean, default=False)


# =========================================================
# 6.8 beneficial_ownership_events — 13D/13G 대량보유 이벤트
# =========================================================
class BeneficialOwnershipEvent(TimestampMixin, Base):
    __tablename__ = "beneficial_ownership_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filing_id: Mapped[int | None] = mapped_column(ForeignKey("filing_events.filing_id"), index=True)
    form_type: Mapped[str | None] = mapped_column(String(20), index=True)  # 13D, 13D_A, 13G, 13G_A
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    investor_id: Mapped[int | None] = mapped_column(ForeignKey("investor_master.investor_id"), index=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    filing_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    event_date: Mapped[dt.date | None] = mapped_column(Date)
    ownership_percent: Mapped[float | None] = mapped_column(PERCENT)
    previous_ownership_percent: Mapped[float | None] = mapped_column(PERCENT)
    ownership_change_percent_point: Mapped[float | None] = mapped_column(PERCENT)
    shares_owned: Mapped[float | None] = mapped_column(SHARES)
    amendment_flag: Mapped[bool | None] = mapped_column(Boolean, default=False)
    activist_flag: Mapped[bool | None] = mapped_column(Boolean, default=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    raw_text: Mapped[str | None] = mapped_column(Text)


# =========================================================
# 6.9 stock_signal_daily — 종목별 일간 ownership signal 요약
# =========================================================
class StockSignalDaily(TimestampMixin, Base):
    __tablename__ = "stock_signal_daily"
    __table_args__ = (
        UniqueConstraint("date", "issuer_id", name="uq_stock_signal_date_issuer"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True, nullable=False)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    insider_buy_value_30d: Mapped[float | None] = mapped_column(MONEY)
    insider_sell_value_30d: Mapped[float | None] = mapped_column(MONEY)
    insider_net_value_30d: Mapped[float | None] = mapped_column(MONEY)
    insider_buy_count_30d: Mapped[int | None] = mapped_column(Integer)
    insider_sell_count_30d: Mapped[int | None] = mapped_column(Integer)
    institutional_buy_score: Mapped[float | None] = mapped_column(Numeric(18, 4))
    institutional_sell_score: Mapped[float | None] = mapped_column(Numeric(18, 4))
    ownership_event_score: Mapped[float | None] = mapped_column(Numeric(18, 4))
    beneficial_ownership_event_count: Mapped[int | None] = mapped_column(Integer)
    final_signal_score: Mapped[float | None] = mapped_column(Numeric(18, 4))


# =========================================================
# 6.10 theme_master — 테마 마스터
# =========================================================
class ThemeMaster(TimestampMixin, Base):
    __tablename__ = "theme_master"

    theme_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    theme_name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)


# =========================================================
# 6.11 theme_constituents — 테마 구성종목
# =========================================================
class ThemeConstituent(TimestampMixin, Base):
    __tablename__ = "theme_constituents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    theme_id: Mapped[int] = mapped_column(ForeignKey("theme_master.theme_id"), index=True)
    issuer_id: Mapped[int | None] = mapped_column(ForeignKey("issuer_master.issuer_id"), index=True)
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)
    weight: Mapped[float | None] = mapped_column(PERCENT)
    start_date: Mapped[dt.date | None] = mapped_column(Date)
    end_date: Mapped[dt.date | None] = mapped_column(Date)


# =========================================================
# 6.12 theme_signal_daily — 테마별 일간 수급 점수
# =========================================================
class ThemeSignalDaily(TimestampMixin, Base):
    __tablename__ = "theme_signal_daily"
    __table_args__ = (
        UniqueConstraint("date", "theme_id", name="uq_theme_signal_date_theme"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True, nullable=False)
    theme_id: Mapped[int | None] = mapped_column(ForeignKey("theme_master.theme_id"), index=True)
    theme_name: Mapped[str | None] = mapped_column(String(100))
    avg_ownership_event_score: Mapped[float | None] = mapped_column(Numeric(18, 4))
    market_cap_weighted_score: Mapped[float | None] = mapped_column(Numeric(18, 4))
    insider_net_value_30d: Mapped[float | None] = mapped_column(MONEY)
    institutional_flow_score: Mapped[float | None] = mapped_column(Numeric(18, 4))
    beneficial_ownership_event_count: Mapped[int | None] = mapped_column(Integer)


# =========================================================
# 6.13 securities_master — CUSIP 키 증권 레퍼런스 / 매핑 캐시
# =========================================================
class SecuritiesMaster(TimestampMixin, Base):
    __tablename__ = "securities_master"

    security_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cusip: Mapped[str | None] = mapped_column(String(12), unique=True, index=True)  # 자연키 (FR-020)
    isin: Mapped[str | None] = mapped_column(String(12))                            # ISO 6166 수식 파생(FR-016)
    figi: Mapped[str | None] = mapped_column(String(20), index=True)                # OpenFIGI 또는 INFOTABLE 폴백
    ticker: Mapped[str | None] = mapped_column(String(20), index=True)              # 매핑 실패 시 NULL
    name: Mapped[str | None] = mapped_column(String(255))
    exchange: Mapped[str | None] = mapped_column(String(50))                        # OpenFIGI exchCode
    security_type: Mapped[str | None] = mapped_column(String(50))                  # OpenFIGI securityType
    market_sector: Mapped[str | None] = mapped_column(String(50))                  # OpenFIGI marketSector
    map_status: Mapped[str | None] = mapped_column(String(20))                     # 'mapped'|'unmapped'|'error'
    map_source: Mapped[str | None] = mapped_column(String(50), default="openfigi") # INV-008
    mapped_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True)) # UTC, INV-003, nullable


__all__ = [
    "IssuerMaster",
    "InvestorMaster",
    "InsiderMaster",
    "FilingEvent",
    "InsiderTransaction",
    "Holding13F",
    "Holding13FChange",
    "BeneficialOwnershipEvent",
    "StockSignalDaily",
    "ThemeMaster",
    "ThemeConstituent",
    "ThemeSignalDaily",
    "SecuritiesMaster",
]
