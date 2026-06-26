"""
토스증권 OAuth 2.0 인증.

Client Credentials Grant 방식으로 access_token 을 발급받고,
만료되기 전에 자동으로 재발급한다.

토큰은 메모리에만 보관한다(파일/DB 저장 안 함).
client_secret 은 Settings(.env)에서만 읽으며 로그에 남기지 않는다.
"""
from __future__ import annotations

import asyncio
import time

import httpx
import structlog

from app.config import Settings

log = structlog.get_logger(__name__)

# 만료 시각보다 이만큼(초) 일찍 갱신해서 경계에서의 401을 피한다.
_REFRESH_MARGIN_SEC = 30


class TossAuth:
    """access_token 의 발급/캐싱/자동 갱신을 담당."""

    def __init__(self, settings: Settings, http: httpx.AsyncClient) -> None:
        self._settings = settings
        self._http = http
        self._token: str | None = None
        self._expires_at: float = 0.0
        self._lock = asyncio.Lock()

    @property
    def _token_url(self) -> str:
        return f"{self._settings.toss_base_url}/oauth2/token"

    def _is_valid(self) -> bool:
        return (
            self._token is not None
            and time.monotonic() < self._expires_at - _REFRESH_MARGIN_SEC
        )

    async def get_token(self) -> str:
        """유효한 access_token 을 반환. 필요하면 새로 발급한다."""
        if self._is_valid():
            return self._token  # type: ignore[return-value]

        async with self._lock:
            # 락 대기 중 다른 코루틴이 이미 갱신했을 수 있으므로 재확인.
            if self._is_valid():
                return self._token  # type: ignore[return-value]
            await self._issue_token()
            return self._token  # type: ignore[return-value]

    async def _issue_token(self) -> None:
        resp = await self._http.post(
            self._token_url,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "grant_type": "client_credentials",
                "client_id": self._settings.toss_client_id,
                "client_secret": self._settings.toss_client_secret,
            },
        )
        if resp.status_code >= 400:
            # 토스가 보내는 실제 사유(error code/message)를 그대로 노출한다.
            body = resp.text[:500]
            log.error("toss.token.failed", status=resp.status_code, body=body)
            raise RuntimeError(
                f"토큰 발급 실패 [{resp.status_code}]: {body}"
            )
        payload = resp.json()

        self._token = payload["access_token"]
        expires_in = int(payload.get("expires_in", 3600))
        self._expires_at = time.monotonic() + expires_in
        log.info("toss.token.issued", expires_in=expires_in)

    def invalidate(self) -> None:
        """401 등으로 토큰이 무효화됐을 때 강제 만료시킨다."""
        self._token = None
        self._expires_at = 0.0
