"""
애플리케이션 설정.

.env 파일에서 값을 읽어 들인다.
client_secret 같은 민감 정보는 코드에 절대 하드코딩하지 않고
여기서 환경변수로만 불러온다.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ===== 토스증권 Open API =====
    toss_client_id: str = Field(..., alias="TOSS_CLIENT_ID")
    toss_client_secret: str = Field(..., alias="TOSS_CLIENT_SECRET")
    toss_base_url: str = Field(
        "https://openapi.tossinvest.com", alias="TOSS_BASE_URL"
    )
    toss_account_seq: str = Field("", alias="TOSS_ACCOUNT_SEQ")

    # ===== 데이터베이스 =====
    database_url: str = Field(..., alias="DATABASE_URL")

    # ===== 앱 =====
    app_env: str = Field("dev", alias="APP_ENV")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    trading_enabled: bool = Field(False, alias="TRADING_ENABLED")


@lru_cache
def get_settings() -> Settings:
    """설정 싱글턴. 앱 전체에서 이 함수로 접근한다."""
    return Settings()  # type: ignore[call-arg]
