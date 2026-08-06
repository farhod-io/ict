import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "ICT Core-Vision Backtester"
    # SQLite by default, can be overridden by DATABASE_URL environment variable
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./ict_backtester.db")
    TZ_NAME: str = "America/New_York"

    # Symbols to download
    NQ_SYMBOL: str = "NQ=F"  # Nasdaq Futures
    ES_SYMBOL: str = "ES=F"  # S&P 500 Futures

    # ---- ICT Strategy Parameters (tunable via UI / API) ----
    # Minimum Fair Value Gap size (in points) per timeframe
    fvg_min_size_1m: float = 1.5
    fvg_min_size_5m: float = 2.0

    # Stop-Loss buffer (in points) added beyond the FVG edge per timeframe
    sl_buffer_1m: float = 2.0
    sl_buffer_3m: float = 4.0
    sl_buffer_5m: float = 6.0
    sl_buffer_15m: float = 12.0
    sl_buffer_1h: float = 24.0

    # Risk-to-Reward target multiplier (TP = entry + risk * rr_ratio)
    rr_ratio: float = 2.0

    # Displacement multiplier for MSS confirmation (body must exceed avg body * this)
    mss_displacement_1m: float = 1.2
    mss_displacement_5m: float = 1.0

    # Silver Bullet session window (EST), format "HH:MM"
    sb_session_start: str = "10:00"
    sb_session_end: str = "11:00"

    # MSS / swing detection window (EST)
    mss_scan_start: str = "09:45"
    mss_scan_end: str = "10:15"
    fvg_scan_start: str = "09:45"
    fvg_scan_end: str = "10:30"
    smt_scan_start: str = "09:30"
    smt_scan_end: str = "09:45"

    # Number of contracts used in automated simulation
    sim_contracts: int = 2
    sim_contract_size: str = "MINI"  # MINI or MICRO
    sim_use_partials: bool = True

    class Config:
        case_sensitive = True


settings = Settings()


def get_strategy_params() -> dict:
    """Return the tunable ICT strategy parameters as a dictionary for the API/UI."""
    s = settings
    return {
        "fvg_min_size_1m": s.fvg_min_size_1m,
        "fvg_min_size_5m": s.fvg_min_size_5m,
        "sl_buffers": {
            "1m": s.sl_buffer_1m,
            "3m": s.sl_buffer_3m,
            "5m": s.sl_buffer_5m,
            "15m": s.sl_buffer_15m,
            "1h": s.sl_buffer_1h,
        },
        "rr_ratio": s.rr_ratio,
        "mss_displacement": {
            "1m": s.mss_displacement_1m,
            "5m": s.mss_displacement_5m,
        },
        "sessions": {
            "silver_bullet": [s.sb_session_start, s.sb_session_end],
            "mss_scan": [s.mss_scan_start, s.mss_scan_end],
            "fvg_scan": [s.fvg_scan_start, s.fvg_scan_end],
            "smt_scan": [s.smt_scan_start, s.smt_scan_end],
        },
        "sim_contracts": s.sim_contracts,
        "sim_contract_size": s.sim_contract_size,
        "sim_use_partials": s.sim_use_partials,
    }


def update_strategy_params(params: dict) -> None:
    """Update tunable ICT strategy parameters at runtime (in-memory)."""
    allowed = {
        "fvg_min_size_1m", "fvg_min_size_5m", "rr_ratio",
        "sl_buffer_1m", "sl_buffer_3m", "sl_buffer_5m", "sl_buffer_15m", "sl_buffer_1h",
        "mss_displacement_1m", "mss_displacement_5m",
        "sb_session_start", "sb_session_end",
        "mss_scan_start", "mss_scan_end",
        "fvg_scan_start", "fvg_scan_end",
        "smt_scan_start", "smt_scan_end",
        "sim_contracts", "sim_contract_size", "sim_use_partials",
    }
    for key, value in params.items():
        if key in allowed:
            setattr(settings, key, value)
