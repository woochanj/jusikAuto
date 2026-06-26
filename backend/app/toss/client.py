"""
토스증권 Open API 클라이언트.

- 인증 헤더(Authorization, X-Tossinvest-Account) 자동 주입
- 401 응답 시 토큰 재발급 후 1회 재시도
- 시세 / 계좌 / 보유 / 주문 엔드포인트 래핑

엔드포인트 경로/필드명은 토스 OpenAPI 문서를 기준으로 했으나,
실제 응답 스키마는 키 발급 후 실호출로 검증해야 한다(아래 TODO 참고).
"""
from __future__ import annotations

from typing import Any

import httpx
import structlog

from app.config import Settings
from app.toss.auth import TossAuth

log = structlog.get_logger(__name__)


class TossAPIError(Exception):
    """토스 API가 에러 응답을 반환했을 때."""

    def __init__(self, status: int, code: str, message: str, request_id: str = "") -> None:
        self.status = status
        self.code = code
        self.message = message
        self.request_id = request_id
        super().__init__(f"[{status}] {code}: {message} (requestId={request_id})")


class TossClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient, auth: TossAuth) -> None:
        self._settings = settings
        self._http = http
        self._auth = auth

    # ------------------------------------------------------------------ #
    # 내부 공통 요청 처리
    # ------------------------------------------------------------------ #
    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        with_account: bool = False,
        _retried: bool = False,
    ) -> Any:
        token = await self._auth.get_token()
        headers = {"Authorization": f"Bearer {token}"}
        if with_account:
            if not self._settings.toss_account_seq:
                raise RuntimeError(
                    "TOSS_ACCOUNT_SEQ 가 설정되지 않았습니다. 계좌 조회 후 .env 에 입력하세요."
                )
            headers["X-Tossinvest-Account"] = self._settings.toss_account_seq

        url = f"{self._settings.toss_base_url}{path}"
        resp = await self._http.request(method, url, params=params, json=json, headers=headers)

        # 토큰 만료/무효 → 한 번만 재발급 후 재시도
        if resp.status_code == 401 and not _retried:
            log.warning("toss.token.unauthorized_retry", path=path)
            self._auth.invalidate()
            return await self._request(
                method, path, params=params, json=json,
                with_account=with_account, _retried=True,
            )

        if resp.status_code >= 400:
            self._raise_api_error(resp)

        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    @staticmethod
    def _raise_api_error(resp: httpx.Response) -> None:
        try:
            err = resp.json().get("error", {})
        except Exception:
            err = {}
        raise TossAPIError(
            status=resp.status_code,
            code=err.get("code", "unknown"),
            message=err.get("message", resp.text[:300]),
            request_id=err.get("requestId", ""),
        )

    # ------------------------------------------------------------------ #
    # 시세 (Market Data) — 인증만 필요, 계좌 헤더 불필요
    # ------------------------------------------------------------------ #
    async def get_prices(self, symbols: list[str]) -> Any:
        """현재가 조회. 여러 종목은 콤마로 묶어 한 번에 조회."""
        return await self._request(
            "GET", "/api/v1/prices", params={"symbol": ",".join(symbols)}
        )

    async def get_orderbook(self, symbol: str) -> Any:
        """호가창 조회."""
        return await self._request("GET", "/api/v1/orderbook", params={"symbol": symbol})

    async def get_candles(
        self, symbol: str, timeframe: str = "1d", *, from_: str | None = None, to: str | None = None
    ) -> Any:
        """캔들(차트) 조회. timeframe: 1m, 5m, 1h, 1d 등."""
        params: dict[str, Any] = {"symbol": symbol, "timeframe": timeframe}
        if from_:
            params["from"] = from_
        if to:
            params["to"] = to
        return await self._request("GET", "/api/v1/candles", params=params)

    async def get_trades(self, symbol: str) -> Any:
        """최근 체결 내역."""
        return await self._request("GET", "/api/v1/trades", params={"symbol": symbol})

    # ------------------------------------------------------------------ #
    # 계좌 / 자산 — 계좌 헤더 필요
    # ------------------------------------------------------------------ #
    async def get_accounts(self) -> Any:
        """내 계좌 목록. accountSeq 확인용 (이건 계좌 헤더 없이 호출)."""
        return await self._request("GET", "/api/v1/accounts")

    async def get_holdings(self) -> Any:
        """보유 종목 조회."""
        return await self._request("GET", "/api/v1/holdings", with_account=True)

    async def get_buying_power(self) -> Any:
        """매수 가능 금액."""
        return await self._request("GET", "/api/v1/buying-power", with_account=True)

    # ------------------------------------------------------------------ #
    # 주문 (Order) — 계좌 헤더 필요. ⚠️ 실거래 발생!
    # ------------------------------------------------------------------ #
    async def create_order(
        self,
        *,
        symbol: str,
        side: str,            # "buy" | "sell"
        order_type: str,      # "market" | "limit"
        quantity: int | None = None,
        amount: int | None = None,
        price: int | None = None,   # limit 주문 시 필수
    ) -> Any:
        """
        주문 생성. ⚠️ 실제 매매가 체결될 수 있다.
        TRADING_ENABLED 가짐 가드는 상위 매매 엔진에서 추가로 적용한다.
        """
        body: dict[str, Any] = {"symbol": symbol, "side": side, "orderType": order_type}
        if quantity is not None:
            body["quantity"] = quantity
        if amount is not None:
            body["amount"] = amount
        if price is not None:
            body["price"] = price
        return await self._request("POST", "/api/v1/orders", json=body, with_account=True)

    async def cancel_order(self, order_id: str) -> Any:
        return await self._request(
            "POST", f"/api/v1/orders/{order_id}/cancel", with_account=True
        )

    async def get_orders(self, *, limit: int = 50) -> Any:
        return await self._request(
            "GET", "/api/v1/orders", params={"limit": limit}, with_account=True
        )
