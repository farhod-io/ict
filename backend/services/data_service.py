import datetime
import pytz
import pandas as pd
import yfinance as yf
from sqlalchemy.orm import Session
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy import func

from ..models import CachedCandle
from ..config import settings

# Setup timezone
NY_TZ = pytz.timezone(settings.TZ_NAME)

def utc_to_ny(dt: datetime.datetime) -> datetime.datetime:
    """Converts a UTC datetime to New York time."""
    if dt.tzinfo is None:
        dt = pytz.utc.localize(dt)
    return dt.astimezone(NY_TZ)

def get_db_candles_for_day(db: Session, symbol: str, day_str: str) -> pd.DataFrame:
    """
    Retrieve candles for a specific day from the database, localized to New York timezone.
    day_str format: YYYY-MM-DD
    """
    # Parse day_str in New York timezone
    start_date = datetime.datetime.strptime(day_str, "%Y-%m-%d")
    ny_start = NY_TZ.localize(datetime.datetime.combine(start_date, datetime.time.min))
    ny_end = NY_TZ.localize(datetime.datetime.combine(start_date, datetime.time.max))

    # Convert NY bounds to UTC to query the database
    utc_start = ny_start.astimezone(pytz.utc).replace(tzinfo=None)
    utc_end = ny_end.astimezone(pytz.utc).replace(tzinfo=None)

    candles = db.query(CachedCandle).filter(
        CachedCandle.symbol == symbol,
        CachedCandle.timestamp >= utc_start,
        CachedCandle.timestamp <= utc_end
    ).order_by(CachedCandle.timestamp.asc())

    candles_list = candles.all()
    if not candles_list:
        return pd.DataFrame()

    # Convert to pandas DataFrame
    data = []
    for c in candles_list:
        # Convert stored naive UTC timestamp to timezone-aware UTC
        utc_ts = pytz.utc.localize(c.timestamp)
        # Convert to New York time
        ny_ts = utc_ts.astimezone(NY_TZ)
        data.append({
            "timestamp": ny_ts,
            "open": c.open,
            "high": c.high,
            "low": c.low,
            "close": c.close,
            "volume": c.volume
        })

    df = pd.DataFrame(data)
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    return df

def save_candles_to_db(db: Session, symbol: str, df: pd.DataFrame):
    """
    Save pandas DataFrame of candles to the database.
    Ensures no duplicates.
    """
    if df.empty:
        return

    for idx, row in df.iterrows():
        # Ensure timestamp is UTC
        if idx.tzinfo is not None:
            utc_timestamp = idx.astimezone(pytz.utc).replace(tzinfo=None)
        else:
            # Assume UTC if naive
            utc_timestamp = idx

        # Insert or ignore duplicates
        candle = CachedCandle(
            symbol=symbol,
            timestamp=utc_timestamp,
            open=float(row["Open"]),
            high=float(row["High"]),
            low=float(row["Low"]),
            close=float(row["Close"]),
            volume=float(row["Volume"]) if "Volume" in row else 0.0
        )
        # We query first to avoid duplicates (SQLite insert-or-ignore workaround)
        exists = db.query(CachedCandle).filter(
            CachedCandle.symbol == symbol,
            CachedCandle.timestamp == utc_timestamp
        ).first()
        if not exists:
            db.add(candle)
    
    db.commit()

def fetch_and_cache_data(db: Session, symbol: str, period: str = "7d") -> bool:
    """
    Download recent intraday candles from Yahoo Finance and cache them in the database.
    """
    try:
        print(f"Downloading {symbol} data for period={period} from Yahoo Finance...")
        df = yf.download(symbol, period=period, interval="1m", progress=False)
        if df.empty:
            print(f"No data returned for {symbol}")
            return False

        # If columns have multi-indices (sometimes yfinance returns this)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # Localize index to UTC if it's naive, or convert to UTC if localized
        if df.index.tzinfo is None:
            df.index = df.index.tz_localize("UTC")
        else:
            df.index = df.index.tz_convert("UTC")

        save_candles_to_db(db, symbol, df)
        print(f"Successfully cached data for {symbol}.")
        return True
    except Exception as e:
        print(f"Error downloading data for {symbol}: {e}")
        return False

def get_available_days(db: Session, symbol: str) -> list[str]:
    """
    Retrieve all dates (YYYY-MM-DD in New York time) that have cached data in the database.
    """
    # Get distinct timestamps from DB
    timestamps = db.query(CachedCandle.timestamp).filter(
        CachedCandle.symbol == symbol
    ).distinct().all()

    # Convert UTC timestamps to New York date strings
    ny_dates = set()
    for ts_tuple in timestamps:
        ts = ts_tuple[0]
        utc_ts = pytz.utc.localize(ts)
        ny_ts = utc_ts.astimezone(NY_TZ)
        ny_dates.add(ny_ts.strftime("%Y-%m-%d"))

    return sorted(list(ny_dates), reverse=True)

def get_all_db_candles(db: Session, symbol: str) -> pd.DataFrame:
    """
    Retrieve all cached candles for a symbol, sorted by timestamp ascending,
    converted to New York timezone.
    """
    candles = db.query(CachedCandle).filter(
        CachedCandle.symbol == symbol
    ).order_by(CachedCandle.timestamp.asc()).all()

    if not candles:
        return pd.DataFrame()

    data = []
    for c in candles:
        utc_ts = pytz.utc.localize(c.timestamp)
        ny_ts = utc_ts.astimezone(NY_TZ)
        data.append({
            "timestamp": ny_ts,
            "open": c.open,
            "high": c.high,
            "low": c.low,
            "close": c.close,
            "volume": c.volume
        })

    df = pd.DataFrame(data)
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    return df
