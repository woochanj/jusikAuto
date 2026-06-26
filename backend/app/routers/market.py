"""
시세 라우터.

프론트가 호출하는 시세 조회 엔드포인트. 내부적으로 TossClient 를 통해
토스 API 를 중계한다(키는 노출하지 않음).
"""
from __future__ import annotations

from fastapi import APIRouter, Query, Request

from app.toss.client import TossClient

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/prices")
async def prices(
    request: Request,
    symbols: str = Query(..., description="콤마로 구분된 종목코드. 예: 005930,000660"),
) -> dict:
    toss: TossClient = request.app.state.toss
    data = await toss.get_prices(symbols.split(","))
    return {"data": data}


@router.get("/orderbook")
async def orderbook(request: Request, symbol: str = Query(...)) -> dict:
    toss: TossClient = request.app.state.toss
    data = await toss.get_orderbook(symbol)
    return {"data": data}


@router.get("/candles")
async def candles(
    request: Request,
    symbol: str = Query(...),
    timeframe: str = Query("1d"),
) -> dict:
    toss: TossClient = request.app.state.toss
    data = await toss.get_candles(symbol, timeframe)
    return {"data": data}
