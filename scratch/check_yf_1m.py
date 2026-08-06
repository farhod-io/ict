import yfinance as yf
df = yf.download("DX-Y.NYB", period="1d", interval="1m", progress=False)
print("DX-Y.NYB 1m:")
print(df.shape)
if not df.empty:
    print(df.head(2))
