import yfinance as yf
import pandas as pd

symbols = ["NQ=F", "ES=F", "YM=F", "DX-Y.NYB"]
for sym in symbols:
    print(f"\n--- Ticker: {sym} ---")
    try:
        df = yf.download(sym, period="5d", interval="1d", progress=False)
        print(f"Columns: {df.columns}")
        print(f"Is MultiIndex: {isinstance(df.columns, pd.MultiIndex)}")
        print(f"Shape: {df.shape}")
        if not df.empty:
            print("First 2 rows:")
            print(df.head(2))
    except Exception as e:
        print(f"Error: {e}")
