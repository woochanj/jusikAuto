"""
FastAPI 진입점.

앱 시작 시 공유 리소스(httpx 클라이언트, 토스 인증/클라이언트)를 만들고,
종료 시 정리한다. 프론트(Expo/웹)는 이 서버의 REST API만 호출한다.
client_secret 은 이 백엔드에만 존재한다.
"""
from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator

import httpx
import structlog
from fastapi import FastAPI

from app.config import get_settings
from app.routers import health, market
from app.toss.auth import TossAuth
from app.toss.client import TossClient

log = structlog.get_logger(__name__)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    http = httpx.AsyncClient(timeout=10.0)
    auth = TossAuth(settings, http)
    toss = TossClient(settings, http, auth)

    # 라우터에서 꺼내 쓸 수 있도록 app.state 에 보관
    app.state.settings = settings
    app.state.http = http
    app.state.auth = auth
    app.state.toss = toss

    log.info("app.startup", env=settings.app_env, trading_enabled=settings.trading_enabled)
    try:
        yield
    finally:
        await http.aclose()
        log.info("app.shutdown")


app = FastAPI(title="jusikAuto API", version="0.1.0", lifespan=lifespan)

app.include_router(health.router)
app.include_router(market.router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "jusikAuto", "docs": "/docs"}
