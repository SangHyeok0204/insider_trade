"""13D/13G 대량보유 이벤트 조회 라우트. 스캐폴드 — Phase 4 확장."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/events", tags=["events"])


@router.get("")
def list_events():
    """13D/13G 이벤트 조회. TODO: 구현."""
    return {"detail": "not implemented yet"}
