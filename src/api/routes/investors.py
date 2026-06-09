"""기관투자자 조회 라우트. 스캐폴드 — Phase 3 확장."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/investors", tags=["investors"])


@router.get("")
def list_investors():
    """기관 마스터 목록. TODO: 구현."""
    return {"detail": "not implemented yet"}
