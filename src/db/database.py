"""SQLAlchemy engine / session 및 선언적 Base 정의.

DB 비종속 설계: ``settings.database_url`` 만 바꾸면 SQLite ↔ PostgreSQL 전환된다.
SQLite 사용 시 멀티스레드(Streamlit) 환경을 위해 check_same_thread 를 끈다.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config.settings import settings

# SQLite 는 기본적으로 동일 스레드만 허용하므로 옵션으로 해제
_connect_args = {"check_same_thread": False} if settings.is_sqlite else {}

engine = create_engine(
    settings.database_url,
    echo=False,
    future=True,
    pool_pre_ping=not settings.is_sqlite,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """모든 ORM 모델의 공통 선언적 베이스."""


def get_session() -> Generator[Session, None, None]:
    """FastAPI 의존성 / 컨텍스트용 세션 제너레이터."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """모든 테이블을 생성한다 (이미 존재하면 건너뜀).

    models 모듈을 import 해야 Base.metadata 에 테이블이 등록된다.
    """
    from src.db import models  # noqa: F401  (메타데이터 등록 목적)

    Base.metadata.create_all(bind=engine)
