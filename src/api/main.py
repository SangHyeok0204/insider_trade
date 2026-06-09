"""FastAPI 애플리케이션 진입점.

대시보드는 DB 에 직접 붙지 않고 이 API 를 통해 조회한다 (계획서 3장).
스캐폴드 단계: 앱/라우터 골격과 health check 만 동작. 각 라우트 핸들러는 Phase 별 구현.

실행:
    uvicorn src.api.main:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI

from src.api.routes import events, holdings, insider, investors, issuers

app = FastAPI(
    title="Global Ownership & Insider Flow API",
    description="미국 기관보유·내부자거래 모니터링 대시보드 백엔드",
    version="0.1.0",
)

app.include_router(issuers.router)
app.include_router(investors.router)
app.include_router(insider.router)
app.include_router(holdings.router)
app.include_router(events.router)


@app.get("/health", tags=["system"])
def health() -> dict:
    """헬스 체크."""
    return {"status": "ok"}
