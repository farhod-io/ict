import sys
import os
import datetime
import pandas as pd
import yfinance as yf
import pytz
from sqlalchemy.orm import Session

# Add directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal, engine, Base
from backend.models import CachedCandle
from backend.services.data_service import save_candles_to_db
from backend.config import settings

def clean_multiindex_columns(df):
    if not df.empty and isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

def download_and_save_1m_chunks(db: Session, symbol: str, start: str, end: str):
    start_dt = datetime.datetime.strptime(start, "%Y-%m-%d")
    end_dt = datetime.datetime.strptime(end, "%Y-%m-%d")
    
    curr = start_dt
    while curr < end_dt:
        nxt = min(curr + datetime.timedelta(days=7), end_dt)
        chunk_start = curr.strftime("%Y-%m-%d")
        chunk_end = nxt.strftime("%Y-%m-%d")
        print(f"Downloading 1m chunk for {symbol}: {chunk_start} to {chunk_end}...")
        try:
            df = yf.download(symbol, start=chunk_start, end=chunk_end, interval="1m", progress=False)
            df = clean_multiindex_columns(df)
            if not df.empty:
                save_candles_to_db(db, symbol, df)
                print(f"Saved {len(df)} 1m candles for {symbol} ({chunk_start} to {chunk_end})")
        except Exception as e:
            print(f"Failed chunk {chunk_start}-{chunk_end} for {symbol}: {e}")
        curr = nxt

def main():
    print("=== POPULATING DATABASE WITH 2 MONTHS OF NQ/ES CANDLES ===")
    db = SessionLocal()
    
    try:
        # 1. Populate April & Early May 5-minute data (April 4 to May 4)
        print("\n--- Downloading & Saving 5m data for April 4 - May 4 ---")
        for symbol in [settings.NQ_SYMBOL, settings.ES_SYMBOL]:
            try:
                print(f"Downloading 5m data for {symbol}...")
                df = yf.download(symbol, start="2026-04-04", end="2026-05-04", interval="5m", progress=False)
                df = clean_multiindex_columns(df)
                if not df.empty:
                    save_candles_to_db(db, symbol, df)
                    print(f"Saved {len(df)} 5m candles for {symbol}")
            except Exception as e:
                print(f"Failed to fetch 5m data for {symbol}: {e}")
                
        # 2. Populate May 1-minute data in chunks (May 4 to June 2)
        print("\n--- Downloading & Saving 1m data for May 4 - June 2 ---")
        for symbol in [settings.NQ_SYMBOL, settings.ES_SYMBOL]:
            download_and_save_1m_chunks(db, symbol, "2026-05-04", "2026-06-02")
            
        print("\n=== POPULATION COMPLETED SUCCESSFULLY ===")
    finally:
        db.close()

if __name__ == "__main__":
    main()
