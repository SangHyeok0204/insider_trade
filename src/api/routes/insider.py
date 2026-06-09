"""내부자 거래(Form 4) 조회 라우트.

스캐폴드: ticker 별 내부자 거래 조회 엔드포인트 골격.
Form4 데이터가 적재되면(Phase 2) 그대로 동작한다.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.db import crud, schemas
from src.db.database import get_session

router = APIRouter(prefix="/insider", tags=["insider"])


@router.get("/transactions", response_model=list[schemas.InsiderTransactionOut])
def list_transactions(
    ticker: str = Query(..., description="조회할 티커 (예: TSLA)"),
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_session),
):
    """ticker 기준 최근 내부자 거래 목록."""
    return crud.list_insider_transactions_by_ticker(db, ticker=ticker, limit=limit)
