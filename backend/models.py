from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, UniqueConstraint
import datetime
from .database import Base

class TradeLog(Base):
    __tablename__ = "trade_logs"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(String, index=True)  # Format: YYYY-MM-DD
    asset = Column(String, index=True)  # NQ or ES
    direction = Column(String)  # BUY or SELL
    entry_time = Column(String)  # HH:MM:SS or ISO string
    entry_price = Column(Float)
    sl_price = Column(Float)
    tp_price = Column(Float)
    exit_time = Column(String, nullable=True)
    exit_price = Column(Float, nullable=True)
    outcome = Column(String)  # WIN, LOSS, PENDING
    notes = Column(String, nullable=True)
    is_automated = Column(Boolean, default=False)
    contracts = Column(Integer, default=1)
    contract_size = Column(String, default="MINI")  # MINI or MICRO
    use_partials = Column(Boolean, default=False)
    tp1_price = Column(Float, nullable=True)
    commission_paid = Column(Float, default=0.0)
    slippage_points = Column(Float, default=0.0)
    pnl_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class CachedCandle(Base):
    __tablename__ = "cached_candles"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True)  # NQ=F or ES=F
    timestamp = Column(DateTime, index=True)  # UTC timestamp
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)

    # Ensure we don't insert duplicate candles
    __table_args__ = (
        UniqueConstraint('symbol', 'timestamp', name='uix_symbol_timestamp'),
    )
