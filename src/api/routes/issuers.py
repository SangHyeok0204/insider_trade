"""발행사(종목) 조회 라우트. 스캐폴드 — Phase 별 확장."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/issuers", tags=["issuers"])


@router.get("")
def list_issuers():
    """종목 마스터 목록. TODO: 구현."""
    return {"detail": "not implemented yet"}
