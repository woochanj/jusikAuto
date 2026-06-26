"""
헬스체크 및 연결 진단 라우터.

/health        : 서버 살아있는지
/health/toss   : 토스 토큰 발급이 되는지 (키 검증)
/health/db     : DB 연결이 되는지
"""
from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy import text

from app.db.database import get_engine
from app.toss.auth import TossAuth

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/toss")
async def health_toss(request: Request) -> dict[str, str]:
    """토스 OAuth 토큰 발급을 시도해서 키가 유효한지 확인한다."""
    auth: TossAuth = request.app.state.auth
    try:
        await auth.get_token()
        return {"status": "ok", "detail": "토스 토큰 발급 성공"}
    except Exception as exc:  # 진단용이라 폭넓게 잡는다
        return {"status": "error", "detail": str(exc)}


@router.get("/db")
async def health_db() -> dict[str, str]:
    """DB 에 SELECT 1 을 날려 연결을 확인한다."""
    try:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ok", "detail": "DB 연결 성공"}
    except Exception as exc:
        return {"status": "error", "detail": str(exc)}
