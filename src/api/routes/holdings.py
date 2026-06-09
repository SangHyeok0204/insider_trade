"""13F 보유 현황 조회 라우트. 스캐폴드 — Phase 3 확장."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/holdings", tags=["holdings"])


@router.get("")
def list_holdings():
    """13F 보유/변화 조회. TODO: 구현."""
    return {"detail": "not implemented yet"}
