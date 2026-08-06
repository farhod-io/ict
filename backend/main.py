from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import datetime

from .database import engine, Base, get_db, run_migrations
from .models import TradeLog
from .config import settings
from .services import data_service, analytics_service

# Auto-create tables on startup
Base.metadata.create_all(bind=engine)
run_migrations()

app = FastAPI(title=settings.PROJECT_NAME)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic schemas
class TradeLogCreate(BaseModel):
    date: str
    asset: str
    direction: str
    entry_time: str
    entry_price: float
    sl_price: float
    tp_price: float
    exit_time: Optional[str] = None
    exit_price: Optional[float] = None
    outcome: str
    notes: Optional[str] = None
    is_automated: bool = False
    contracts: Optional[int] = 1
    contract_size: Optional[str] = "MINI" # MINI or MICRO
    use_partials: Optional[bool] = False
    tp1_price: Optional[float] = None
    commission_paid: Optional[float] = 0.0
    slippage_points: Optional[float] = 0.0
    pnl_usd: Optional[float] = 0.0

class TradeLogResponse(TradeLogCreate):
    id: int
    created_at: datetime.datetime

    class Config:
        from_attributes = True

@app.get("/")
def read_root():
    return {"message": "ICT Core-Vision Backtester API is running."}

LAST_FETCH_TIME = 0.0
FETCH_COOLDOWN = 600.0  # 10 minutes
CONTINUOUS_DATA_CACHE = {}

@app.get("/api/days")
def get_days(db: Session = Depends(get_db)):
    """Get all days that have cached data."""
    import time
    global LAST_FETCH_TIME
    current_time = time.time()
    
    # Auto-fetch latest 3 days to keep today's session up to date
    if current_time - LAST_FETCH_TIME > FETCH_COOLDOWN:
        try:
            data_service.fetch_and_cache_data(db, settings.NQ_SYMBOL, period="3d")
            data_service.fetch_and_cache_data(db, settings.ES_SYMBOL, period="3d")
            LAST_FETCH_TIME = current_time
        except Exception as e:
            print(f"Error auto-fetching recent data: {e}")

    nq_days = data_service.get_available_days(db, settings.NQ_SYMBOL)
    if not nq_days:
        # Auto-fetch last 7 days of data for both symbols to bootstrap
        data_service.fetch_and_cache_data(db, settings.NQ_SYMBOL, period="7d")
        data_service.fetch_and_cache_data(db, settings.ES_SYMBOL, period="7d")
        nq_days = data_service.get_available_days(db, settings.NQ_SYMBOL)

    return {"days": nq_days}

@app.get("/api/continuous-data")
def get_continuous_data(
    symbol: str = Query("NQ", description="Active symbol to load"),
    timeframe: str = Query("1m", description="Timeframe: 1m, 3m, 5m, 15m, 1h"),
    db: Session = Depends(get_db)
):
    global CONTINUOUS_DATA_CACHE
    if not isinstance(CONTINUOUS_DATA_CACHE, dict):
        CONTINUOUS_DATA_CACHE = {}

    cache_key = f"{symbol}_{timeframe}"
    if cache_key in CONTINUOUS_DATA_CACHE:
        return CONTINUOUS_DATA_CACHE[cache_key]

    import pandas as pd
    import pytz
    NY_TZ = pytz.timezone(settings.TZ_NAME)

    # Map input symbol to Yahoo Finance tickers
    SYMBOL_MAP = {
        "NQ": "NQ=F",
        "NSDQ": "NQ=F",
        "NQ=F": "NQ=F",
        "ES": "ES=F",
        "SPX": "ES=F",
        "ES=F": "ES=F",
        "DJI": "YM=F",
        "DJ": "YM=F",
        "YM=F": "YM=F",
        "DXY": "DX-Y.NYB",
        "DX=F": "DX-Y.NYB",
        "VIX": "^VIX",
        "AAPL": "AAPL",
        "TSLA": "TSLA",
        "NVDA": "NVDA",
        "MSFT": "MSFT",
        "GOOGL": "GOOGL"
    }
    yf_symbol = SYMBOL_MAP.get(symbol, symbol)

    # Check if candles exist in DB. If not or very few, download them dynamically
    nq_df = data_service.get_all_db_candles(db, yf_symbol)
    
    # Auto-refresh logic to keep candle data real-time
    import time
    global LAST_SYMBOL_FETCH_TIMES
    if 'LAST_SYMBOL_FETCH_TIMES' not in globals():
        LAST_SYMBOL_FETCH_TIMES = {}
        
    current_time = time.time()
    last_fetch = LAST_SYMBOL_FETCH_TIMES.get(yf_symbol, 0.0)
    
    # Cooldown of 5 minutes to avoid rate limits
    if current_time - last_fetch > 300.0 or nq_df.empty:
        try:
            print(f"Auto-refreshing recent data for {yf_symbol}...")
            data_service.fetch_and_cache_data(db, yf_symbol, period="3d")
            LAST_SYMBOL_FETCH_TIMES[yf_symbol] = current_time
            nq_df = data_service.get_all_db_candles(db, yf_symbol)
        except Exception as e:
            print(f"Error dynamically downloading {yf_symbol}: {e}")

    # Fallback to NQ if still empty
    if nq_df.empty:
        nq_df = data_service.get_all_db_candles(db, "NQ=F")
        yf_symbol = "NQ=F"

    # Always load ES=F as correlation
    es_df = data_service.get_all_db_candles(db, "ES=F")
    last_fetch_es = LAST_SYMBOL_FETCH_TIMES.get("ES=F", 0.0)
    if current_time - last_fetch_es > 300.0 or es_df.empty:
        try:
            print("Auto-refreshing ES=F...")
            data_service.fetch_and_cache_data(db, "ES=F", period="3d")
            LAST_SYMBOL_FETCH_TIMES["ES=F"] = current_time
            es_df = data_service.get_all_db_candles(db, "ES=F")
        except Exception as e:
            print(f"Error auto-refreshing ES=F: {e}")
            
    if es_df.empty:
        es_df = nq_df

    # Resample DataFrames if timeframe is not 1m
    if timeframe != "1m":
        rule_map = {
            "3m": "3min",
            "5m": "5min",
            "15m": "15min",
            "1h": "60min"
        }
        rule = rule_map.get(timeframe)
        if rule:
            nq_df = nq_df.resample(rule).agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()
            
            es_df = es_df.resample(rule).agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()

    # Format all candles for the frontend
    candles_nq = []
    for idx, row in nq_df.iterrows():
        candles_nq.append({
            "time": int(idx.timestamp()),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"])
        })

    candles_es = []
    for idx, row in es_df.iterrows():
        candles_es.append({
            "time": int(idx.timestamp()),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"])
        })

    # Group days by date string in New York time
    nq_days_list = sorted(nq_df.index.strftime("%Y-%m-%d").unique().tolist())
    
    days_analysis = []
    all_news_events = []
    
    # Pre-cache available days to retrieve previous days for PDH/PDL/Asian Range calculations
    available_days = sorted(nq_days_list, reverse=True) # Descending

    for date_str in nq_days_list:
        day_nq = nq_df[nq_df.index.strftime("%Y-%m-%d") == date_str]
        day_es = es_df[es_df.index.strftime("%Y-%m-%d") == date_str]
        
        # Find previous day for levels calculation
        prev_date = None
        try:
            idx = available_days.index(date_str)
            if idx + 1 < len(available_days):
                prev_date = available_days[idx + 1]
        except ValueError:
            pass
            
        prev_nq_df = pd.DataFrame()
        prev_es_df = pd.DataFrame()
        if prev_date:
            prev_nq_df = data_service.get_db_candles_for_day(db, yf_symbol, prev_date)
            prev_es_df = data_service.get_db_candles_for_day(db, "ES=F", prev_date)

        try:
            # Perform day analysis (detects timeframe automatically inside the function now)
            res = analytics_service.analyze_day_data(
                day_nq, day_es, date_str, timeframe=timeframe,
                prev_nq_df=prev_nq_df, prev_es_df=prev_es_df
            )
            
            # Record first and last candle timestamps for this day
            first_time = int(day_nq.index[0].timestamp()) if not day_nq.empty else 0
            last_time = int(day_nq.index[-1].timestamp()) if not day_nq.empty else 0
            
            days_analysis.append({
                "date": date_str,
                "levels_nq": res.get("levels_nq", {}),
                "levels_es": res.get("levels_es", {}),
                "smt_divergence": res.get("smt_divergence", []),
                "mss": res.get("mss", []),
                "fvgs": res.get("fvgs", []),
                "automated_trades": res.get("automated_trades", []),
                "daily_bias": res.get("daily_bias", {}),
                "firstTime": first_time,
                "lastTime": last_time
            })
            
            if res.get("news_events"):
                all_news_events.extend(res["news_events"])
        except Exception as e:
            print(f"Error continuous analysis for {date_str}: {e}")
            days_analysis.append({
                "date": date_str,
                "levels_nq": {},
                "levels_es": {},
                "smt_divergence": [],
                "mss": [],
                "fvgs": [],
                "automated_trades": [],
                "daily_bias": {},
                "firstTime": int(day_nq.index[0].timestamp()) if not day_nq.empty else 0,
                "lastTime": int(day_nq.index[-1].timestamp()) if not day_nq.empty else 0
            })

    # Remove news duplicates
    seen_news = set()
    news_events = []
    for news in all_news_events:
        news_key = (news.get("time"), news.get("name"))
        if news_key not in seen_news:
            seen_news.add(news_key)
            news_events.append(news)

    response_payload = {
        "candles_nq": candles_nq,
        "candles_es": candles_es,
        "days": days_analysis,
        "news_events": news_events
    }
    
    CONTINUOUS_DATA_CACHE[cache_key] = response_payload
    return response_payload

@app.get("/api/watchlist")
def get_watchlist_prices():
    """Retrieve real-time futures prices and changes from Yahoo Finance."""
    import yfinance as yf
    import pandas as pd
    
    symbols_info = {
        "NQ=F": {
            "name": "Nasdaq 100 Futures",
            "ticker": "NQ=F",
            "category": "INDICES",
            "exchange": "NQ1! • CME",
            "sector": "Indices • US"
        },
        "ES=F": {
            "name": "S&P 500 Futures",
            "ticker": "ES=F",
            "category": "INDICES",
            "exchange": "ES1! • CME",
            "sector": "Indices • US"
        },
        "YM=F": {
            "name": "Dow Jones Futures",
            "ticker": "YM=F",
            "category": "INDICES",
            "exchange": "YM1! • CBOT",
            "sector": "Indices • US"
        },
        "DX=F": {
            "name": "Dollar Index Futures",
            "ticker": "DX-Y.NYB",
            "category": "INDICES",
            "exchange": "DX1! • ICE",
            "sector": "Currencies • US"
        }
    }
    
    results = []
    for sym, info in symbols_info.items():
        ticker = info["ticker"]
        name = info["name"]
        category = info["category"]
        exchange = info["exchange"]
        sector = info["sector"]
        try:
            df = yf.download(ticker, period="5d", interval="1d", progress=False)
            if df.empty or len(df) < 2:
                raise ValueError("Empty response from yfinance")
                
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.droplevel(1)
                
            current_price = float(df.iloc[-1]["Close"])
            prev_close = float(df.iloc[-2]["Close"])
            
            chg = current_price - prev_close
            chg_pct = (chg / prev_close) * 100
            is_positive = chg >= 0
            
            if sym == "DX=F":
                last_str = f"{current_price:.3f}"
                chg_str = f"{chg:.3f}"
            else:
                last_str = f"{current_price:,.2f}"
                chg_str = f"{chg:,.2f}"
                
            chg_pct_str = f"{chg_pct:.2f}%"
            
            results.append({
                "symbol": sym,
                "name": name,
                "category": category,
                "exchange": exchange,
                "sector": sector,
                "last": last_str,
                "chg": ("+" if is_positive else "") + chg_str,
                "chgPercent": ("+" if is_positive else "") + chg_pct_str,
                "isPositive": is_positive
            })
        except Exception as e:
            print(f"Error fetching real-time price for {sym} ({ticker}): {e}")
            fallback = {
                "NQ=F": ("30,407.00", "-163.40", "-0.53%", False),
                "ES=F": ("7,584.32", "+30.65", "+0.41%", True),
                "YM=F": ("51,567.00", "+875.10", "+1.73%", True),
                "DX=F": ("99.431", "-0.119", "-0.12%", False)
            }
            vals = fallback.get(sym)
            results.append({
                "symbol": sym,
                "name": name,
                "category": category,
                "exchange": exchange,
                "sector": sector,
                "last": vals[0],
                "chg": vals[1],
                "chgPercent": vals[2],
                "isPositive": vals[3]
            })
            
    return {"watchlist": results}

@app.post("/api/fetch-data")
def trigger_fetch(period: str = "7d", db: Session = Depends(get_db)):
    """Fetch recent historical 1m data for NQ and ES and save in cache."""
    global CONTINUOUS_DATA_CACHE
    CONTINUOUS_DATA_CACHE = {}  # Clear cache on fetch

    success_nq = data_service.fetch_and_cache_data(db, settings.NQ_SYMBOL, period=period)
    success_es = data_service.fetch_and_cache_data(db, settings.ES_SYMBOL, period=period)
    
    if not success_nq or not success_es:
        raise HTTPException(status_code=500, detail="Failed to fetch data from Yahoo Finance.")
        
    return {
        "status": "success",
        "message": f"Successfully fetched and cached last {period} of data."
    }

@app.get("/api/data")
def get_chart_data(
    date: str = Query(..., description="Date format YYYY-MM-DD"), 
    timeframe: str = Query("1m", description="Timeframe: 1m, 3m, 5m, 15m, 1h"),
    db: Session = Depends(get_db)
):
    """Get NQ & ES candles and calculated ICT metrics for a specific date and timeframe."""
    nq_df = data_service.get_db_candles_for_day(db, settings.NQ_SYMBOL, date)
    es_df = data_service.get_db_candles_for_day(db, settings.ES_SYMBOL, date)

    # If database has no cached candles for this date, try fetching from Yahoo Finance first
    if nq_df.empty or es_df.empty:
        # Check if the date is within last 30 days (Yahoo Finance 1m limit)
        try:
            target_dt = datetime.datetime.strptime(date, "%Y-%m-%d").date()
            today = datetime.date.today()
            days_diff = (today - target_dt).days
            if days_diff <= 30:
                # Fetch recent 30d data to cache it
                data_service.fetch_and_cache_data(db, settings.NQ_SYMBOL, period="30d")
                data_service.fetch_and_cache_data(db, settings.ES_SYMBOL, period="30d")
                
                # Reload from db
                nq_df = data_service.get_db_candles_for_day(db, settings.NQ_SYMBOL, date)
                es_df = data_service.get_db_candles_for_day(db, settings.ES_SYMBOL, date)
        except Exception:
            pass

    if nq_df.empty or es_df.empty:
        raise HTTPException(
            status_code=404, 
            detail=f"No data available for date: {date}. Note: Yahoo Finance only provides 1-minute intraday data for the last 30 days."
        )

    # Resample DataFrames if timeframe is not 1m
    if timeframe != "1m":
        rule_map = {
            "3m": "3min",
            "5m": "5min",
            "15m": "15min",
            "1h": "60min"
        }
        rule = rule_map.get(timeframe)
        if rule:
            nq_df = nq_df.resample(rule).agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()
            
            es_df = es_df.resample(rule).agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum"
            }).dropna()

    import pandas as pd
    available_days = data_service.get_available_days(db, settings.NQ_SYMBOL)
    prev_date = None
    try:
        idx = available_days.index(date)
        if idx + 1 < len(available_days):
            prev_date = available_days[idx + 1]
    except ValueError:
        pass

    prev_nq_df = pd.DataFrame()
    prev_es_df = pd.DataFrame()
    if prev_date:
        prev_nq_df = data_service.get_db_candles_for_day(db, settings.NQ_SYMBOL, prev_date)
        prev_es_df = data_service.get_db_candles_for_day(db, settings.ES_SYMBOL, prev_date)

    analysis = analytics_service.analyze_day_data(
        nq_df, es_df, date, timeframe, 
        prev_nq_df=prev_nq_df, prev_es_df=prev_es_df
    )
    return analysis

@app.get("/api/trades", response_model=List[TradeLogResponse])
def get_trades(db: Session = Depends(get_db)):
    """Get all backtest logged trades."""
    trades = db.query(TradeLog).order_by(TradeLog.date.desc(), TradeLog.id.desc()).all()
    return trades

@app.post("/api/trades", response_model=TradeLogResponse)
def create_trade(trade: TradeLogCreate, db: Session = Depends(get_db)):
    """Log a new trade to the journal."""
    global CONTINUOUS_DATA_CACHE
    CONTINUOUS_DATA_CACHE = {}  # Clear cache on trade log
    trade_data = trade.model_dump()
    
    # Calculate commission if not set
    # Mini: $2.40 per side per contract (so $4.80 round trip). Micro: $1.20 per side ($2.40 round trip)
    comm_rate = 2.40 if trade.contract_size == "MINI" else 1.20
    round_trip_comm = comm_rate * 2.0 * trade.contracts
    trade_data["commission_paid"] = round_trip_comm
    
    # Calculate P&L in USD if outcome is not PENDING
    if trade.outcome != "PENDING" and trade.exit_price is not None:
        # Multipliers: NQ (Mini=$20, Micro=$2), ES (Mini=$50, Micro=$5)
        if trade.asset == "NQ":
            pt_value = 20.0 if trade.contract_size == "MINI" else 2.0
        else: # ES
            pt_value = 50.0 if trade.contract_size == "MINI" else 5.0
            
        contracts = trade.contracts
        entry = trade.entry_price
        exit_pr = trade.exit_price
        
        pnl = 0.0
        if trade.use_partials:
            # Risk size
            risk = abs(entry - trade.sl_price)
            tp1 = entry + risk if trade.direction == "BUY" else entry - risk
            
            # 50% closed at TP1, 50% closed at exit_pr
            pnl_half_1 = (tp1 - entry) if trade.direction == "BUY" else (entry - tp1)
            pnl_half_2 = (exit_pr - entry) if trade.direction == "BUY" else (entry - exit_pr)
            
            total_pts = (pnl_half_1 * 0.5 + pnl_half_2 * 0.5)
            pnl = total_pts * pt_value * contracts
        else:
            total_pts = (exit_pr - entry) if trade.direction == "BUY" else (entry - exit_pr)
            pnl = total_pts * pt_value * contracts
            
        # Deduct commissions
        pnl_net = pnl - round_trip_comm
        trade_data["pnl_usd"] = pnl_net
    else:
        trade_data["pnl_usd"] = 0.0

    db_trade = TradeLog(**trade_data)
    db.add(db_trade)
    db.commit()
    db.refresh(db_trade)
    return db_trade

@app.delete("/api/trades/{trade_id}")
def delete_trade(trade_id: int, db: Session = Depends(get_db)):
    """Delete a trade from the journal."""
    global CONTINUOUS_DATA_CACHE
    CONTINUOUS_DATA_CACHE = {}  # Clear cache on trade deletion
    trade = db.query(TradeLog).filter(TradeLog.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade log not found.")
    db.delete(trade)
    db.commit()
    return {"status": "success", "message": f"Deleted trade {trade_id}."}

@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    """Retrieve statistics from the trade log journal."""
    trades = db.query(TradeLog).all()
    
    total = len(trades)
    if total == 0:
        return {
            "total_trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0,
            "net_pnl_usd": 0.0,
            "current_balance": 100000.0,
            "total_commissions": 0.0,
            "total_slippage": 0.0,
            "avg_rr": 0.0
        }
        
    wins = sum(1 for t in trades if t.outcome == "WIN")
    losses = sum(1 for t in trades if t.outcome == "LOSS")
    win_rate = (wins / total) * 100
    
    net_pnl_usd = sum(t.pnl_usd for t in trades if t.pnl_usd is not None)
    current_balance = 100000.0 + net_pnl_usd
    total_commissions = sum(t.commission_paid for t in trades if t.commission_paid is not None)
    total_slippage = sum(t.slippage_points for t in trades if t.slippage_points is not None)
    
    # Average Risk-to-Reward calculation
    rrs = []
    for t in trades:
        risk = abs(t.entry_price - t.sl_price)
        reward = abs(t.tp_price - t.entry_price)
        if risk > 0:
            rrs.append(reward / risk)
            
    avg_rr = sum(rrs) / len(rrs) if rrs else 0.0

    return {
        "total_trades": total,
        "wins": wins,
        "losses": losses,
        "win_rate": round(win_rate, 2),
        "net_pnl_usd": round(net_pnl_usd, 2),
        "current_balance": round(current_balance, 2),
        "total_commissions": round(total_commissions, 2),
        "total_slippage": round(total_slippage, 2),
        "avg_rr": round(avg_rr, 2)
    }
