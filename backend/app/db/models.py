"""
데이터베이스 모델 (테이블 정의).

수집/저장 대상:
- PriceSnapshot : 시세 모니터링 시 주기적으로 찍는 현재가 스냅샷
- Candle        : 캔들(차트) 데이터
- OrderRecord   : 봇이 낸 주문의 로컬 기록 (토스 주문과 매칭)
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PriceSnapshot(Base):
    """시세 모니터링 중 일정 주기로 저장하는 현재가 스냅샷."""

    __tablename__ = "price_snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    price: Mapped[float] = mapped_column(Numeric(20, 4))
    change: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    change_percent: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )


class Candle(Base):
    """캔들(차트) 데이터. (symbol, timeframe, open_time) 유니크."""

    __tablename__ = "candles"
    __table_args__ = (
        UniqueConstraint("symbol", "timeframe", "open_time", name="uq_candle"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    timeframe: Mapped[str] = mapped_column(String(8))  # 1m, 5m, 1h, 1d ...
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    open: Mapped[float] = mapped_column(Numeric(20, 4))
    high: Mapped[float] = mapped_column(Numeric(20, 4))
    low: Mapped[float] = mapped_column(Numeric(20, 4))
    close: Mapped[float] = mapped_column(Numeric(20, 4))
    volume: Mapped[float] = mapped_column(Numeric(24, 4))


class OrderRecord(Base):
    """봇이 생성한 주문의 로컬 기록."""

    __tablename__ = "order_records"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    toss_order_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    side: Mapped[str] = mapped_column(String(8))          # buy | sell
    order_type: Mapped[str] = mapped_column(String(8))    # market | limit
    quantity: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="submitted")
    strategy: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )
