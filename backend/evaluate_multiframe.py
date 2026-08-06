import sys
import os
import pandas as pd
import numpy as np
import yfinance as yf
import pytz
import datetime

# Setup timezone
NY_TZ = pytz.timezone("America/New_York")

def resample_df(df, timeframe_str):
    """Resamples 1m data to target timeframe (e.g. '3min', '5min', '15min')."""
    resampled = df.resample(timeframe_str).agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum"
    }).dropna()
    return resampled

def run_analytics_on_df(nq_df, es_df, target_date_str, timeframe_pts_buffer):
    """
    Analyzes historical data for NQ and ES on a target date to find ICT levels,
    SMT, MSS, FVGs, and simulates Silver Bullet entries.
    All data inputs are localized to New York time.
    """
    # Filter data for the target date (00:00 to 16:00 EST)
    day_nq = nq_df[nq_df.index.strftime("%Y-%m-%d") == target_date_str]
    day_es = es_df[es_df.index.strftime("%Y-%m-%d") == target_date_str]

    if day_nq.empty or day_es.empty:
        return []

    # Align indices (inner join) to match times exactly
    common_idx = day_nq.index.intersection(day_es.index)
    day_nq = day_nq.loc[common_idx]
    day_es = day_es.loc[common_idx]

    # 1. Identify Midnight Open Price (00:00 EST or first bar after)
    midnight_candles_nq = day_nq[day_nq.index.time >= datetime.time(0, 0)]
    if midnight_candles_nq.empty:
        return []
    midnight_open_nq = float(midnight_candles_nq.iloc[0]["open"])

    midnight_candles_es = day_es[day_es.index.time >= datetime.time(0, 0)]
    if midnight_candles_es.empty:
        return []
    midnight_open_es = float(midnight_candles_es.iloc[0]["open"])

    # 2. Identify Pre-Market High/Low (00:00 to 09:30 EST)
    pre_market_nq = day_nq[(day_nq.index.time >= datetime.time(0, 0)) & (day_nq.index.time < datetime.time(9, 30))]
    pre_market_es = day_es[(day_es.index.time >= datetime.time(0, 0)) & (day_es.index.time < datetime.time(9, 30))]

    pm_high_nq = float(pre_market_nq["high"].max()) if not pre_market_nq.empty else None
    pm_low_nq = float(pre_market_nq["low"].min()) if not pre_market_nq.empty else None

    pm_high_es = float(pre_market_es["high"].max()) if not pre_market_es.empty else None
    pm_low_es = float(pre_market_es["low"].min()) if not pre_market_es.empty else None

    # 3. Identify 09:30 AM Open
    market_candles_nq = day_nq[day_nq.index.time >= datetime.time(9, 30)]
    open_930_nq = float(market_candles_nq.iloc[0]["open"]) if not market_candles_nq.empty else None

    # 4. SMT Divergence Scan (09:30 - 09:45 EST)
    # Check if NQ breaks pre-market high/low but ES does not, or vice versa
    sweep_window = day_nq[(day_nq.index.time >= datetime.time(9, 30)) & (day_nq.index.time <= datetime.time(9, 45))]
    has_smt = False
    for idx in sweep_window.index:
        nq_bar = day_nq.loc[idx]
        es_bar = day_es.loc[idx]

        # Bearish SMT
        if pm_high_nq and pm_high_es:
            if (nq_bar["high"] > pm_high_nq) and (es_bar["high"] <= pm_high_es):
                has_smt = True
                break
            elif (es_bar["high"] > pm_high_es) and (nq_bar["high"] <= pm_high_nq):
                has_smt = True
                break

        # Bullish SMT
        if pm_low_nq and pm_low_es:
            if (nq_bar["low"] < pm_low_nq) and (es_bar["low"] >= pm_low_es):
                has_smt = True
                break
            elif (es_bar["low"] < pm_low_es) and (nq_bar["low"] >= pm_low_nq):
                has_smt = True
                break

    # 5. Find Swing Highs & Swing Lows in NQ to identify MSS
    morning_nq = day_nq[(day_nq.index.time >= datetime.time(9, 30)) & (day_nq.index.time <= datetime.time(10, 0))]
    
    swing_highs = []
    swing_lows = []
    
    # Use window size of 2 for swings
    for i in range(2, len(morning_nq) - 2):
        # Swing High
        if (morning_nq.iloc[i]["high"] > morning_nq.iloc[i-1]["high"] and
            morning_nq.iloc[i]["high"] > morning_nq.iloc[i-2]["high"] and
            morning_nq.iloc[i]["high"] > morning_nq.iloc[i+1]["high"] and
            morning_nq.iloc[i]["high"] > morning_nq.iloc[i+2]["high"]):
            swing_highs.append({
                "time": morning_nq.index[i],
                "price": float(morning_nq.iloc[i]["high"])
            })
        
        # Swing Low
        if (morning_nq.iloc[i]["low"] < morning_nq.iloc[i-1]["low"] and
            morning_nq.iloc[i]["low"] < morning_nq.iloc[i-2]["low"] and
            morning_nq.iloc[i]["low"] < morning_nq.iloc[i+1]["low"] and
            morning_nq.iloc[i]["low"] < morning_nq.iloc[i+2]["low"]):
            swing_lows.append({
                "time": morning_nq.index[i],
                "price": float(morning_nq.iloc[i]["low"])
            })

    # 6. Scan for MSS (09:45 to 10:15 EST)
    mss_candidates = day_nq[(day_nq.index.time >= datetime.time(9, 45)) & (day_nq.index.time <= datetime.time(10, 15))]
    active_mss = None

    for idx, row in mss_candidates.iterrows():
        close_price = row["close"]
        recent_highs = [sh for sh in swing_highs if sh["time"] < idx]
        if recent_highs:
            highest_sh = max([sh["price"] for sh in recent_highs])
            if close_price > highest_sh:
                active_mss = {"type": "BULLISH", "time": idx}
                break

        recent_lows = [sl for sl in swing_lows if sl["time"] < idx]
        if recent_lows:
            lowest_sl = min([sl["price"] for sl in recent_lows])
            if close_price < lowest_sl:
                active_mss = {"type": "BEARISH", "time": idx}
                break

    # 7. Detect Fair Value Gaps (09:45 to 10:30 EST)
    fvg_candidates = day_nq[(day_nq.index.time >= datetime.time(9, 45)) & (day_nq.index.time <= datetime.time(10, 30))]
    detected_fvgs = []
    
    for i in range(2, len(fvg_candidates)):
        c0 = fvg_candidates.iloc[i-2]
        c1 = fvg_candidates.iloc[i-1]
        c2 = fvg_candidates.iloc[i]
        
        t0 = fvg_candidates.index[i-2]
        t1 = fvg_candidates.index[i-1]
        t2 = fvg_candidates.index[i]

        if c2["low"] > c0["high"] + 1.0:
            detected_fvgs.append({
                "type": "BULLISH",
                "top": float(c2["low"]),
                "bottom": float(c0["high"]),
                "time": t1,
                "status": "ACTIVE"
            })
        elif c2["high"] < c0["low"] - 1.0:
            detected_fvgs.append({
                "type": "BEARISH",
                "top": float(c0["low"]),
                "bottom": float(c2["high"]),
                "time": t1,
                "status": "ACTIVE"
            })

    # 8. Silver Bullet Simulation (10:00 to 11:00 EST)
    sb_window = day_nq[(day_nq.index.time >= datetime.time(10, 0)) & (day_nq.index.time <= datetime.time(11, 0))]
    trades = []
    
    if active_mss and detected_fvgs:
        mss_type = active_mss["type"]
        matching_fvgs = [f for f in detected_fvgs if f["type"] == mss_type]
        
        for idx, row in sb_window.iterrows():
            if trades:
                break # 1 trade per day
                
            for fvg in matching_fvgs:
                if mss_type == "BULLISH" and fvg["status"] == "ACTIVE":
                    if row["low"] <= fvg["top"] and row["high"] >= fvg["bottom"]:
                        entry_price = fvg["top"]
                        sl_price = fvg["bottom"] - timeframe_pts_buffer
                        risk = entry_price - sl_price
                        
                        if risk <= 0:
                            continue
                            
                        tp_price = entry_price + (risk * 2.0)
                        
                        fvg["status"] = "RETESTED"
                        exit_time, exit_price, outcome = simulate_trade_exit(
                            day_nq, idx, "BUY", entry_price, sl_price, tp_price
                        )
                        trades.append({
                            "direction": "BUY",
                            "entry_price": entry_price,
                            "sl_price": sl_price,
                            "tp_price": tp_price,
                            "exit_price": exit_price,
                            "outcome": outcome
                        })
                        break
                        
                elif mss_type == "BEARISH" and fvg["status"] == "ACTIVE":
                    if row["high"] >= fvg["bottom"] and row["low"] <= fvg["top"]:
                        entry_price = fvg["bottom"]
                        sl_price = fvg["top"] + timeframe_pts_buffer
                        risk = sl_price - entry_price
                        
                        if risk <= 0:
                            continue
                            
                        tp_price = entry_price - (risk * 2.0)
                        
                        fvg["status"] = "RETESTED"
                        exit_time, exit_price, outcome = simulate_trade_exit(
                            day_nq, idx, "SELL", entry_price, sl_price, tp_price
                        )
                        trades.append({
                            "direction": "SELL",
                            "entry_price": entry_price,
                            "sl_price": sl_price,
                            "tp_price": tp_price,
                            "exit_price": exit_price,
                            "outcome": outcome
                        })
                        break
    return trades

def simulate_trade_exit(df, entry_time, direction, entry_price, sl, tp):
    post_entry = df[df.index > entry_time]
    for idx, row in post_entry.iterrows():
        if direction == "BUY":
            if row["low"] <= sl:
                return idx, float(sl), "LOSS"
            if row["high"] >= tp:
                return idx, float(tp), "WIN"
        else:
            if row["high"] >= sl:
                return idx, float(sl), "LOSS"
            if row["low"] <= tp:
                return idx, float(tp), "WIN"
    if not post_entry.empty:
        final_close = float(post_entry.iloc[-1]["close"])
        outcome = "WIN" if (final_close > entry_price if direction == "BUY" else final_close < entry_price) else "LOSS"
        return post_entry.index[-1], final_close, outcome
    return None, None, "LOSS"

def main():
    print("Multi-Timeframe Backtest Comparison (Last 7 Days)...")
    
    # Download raw 1m data for NQ and ES
    nq_raw = yf.download("NQ=F", period="7d", interval="1m", progress=False)
    es_raw = yf.download("ES=F", period="7d", interval="1m", progress=False)
    
    if nq_raw.empty or es_raw.empty:
        print("Failed to download data.")
        return

    # Columns fix
    if isinstance(nq_raw.columns, pd.MultiIndex): nq_raw.columns = nq_raw.columns.get_level_values(0)
    if isinstance(es_raw.columns, pd.MultiIndex): es_raw.columns = es_raw.columns.get_level_values(0)
    
    # Map index names to lower
    nq_raw.columns = nq_raw.columns.str.lower()
    es_raw.columns = es_raw.columns.str.lower()

    # Timezones conversion
    if nq_raw.index.tzinfo is None: nq_raw.index = nq_raw.index.tz_localize("UTC").tz_convert("America/New_York")
    else: nq_raw.index = nq_raw.index.tz_convert("America/New_York")
        
    if es_raw.index.tzinfo is None: es_raw.index = es_raw.index.tz_localize("UTC").tz_convert("America/New_York")
    else: es_raw.index = es_raw.index.tz_convert("America/New_York")

    # Get available days
    unique_days = sorted(list(set(nq_raw.index.strftime("%Y-%m-%d").unique())))
    print(f"Available dates: {unique_days}")
    
    timeframes = {
        "1m": {"resample_rule": "1min", "buffer": 2.0},
        "3m": {"resample_rule": "3min", "buffer": 4.0},
        "5m": {"resample_rule": "5min", "buffer": 6.0},
        "15m": {"resample_rule": "15min", "buffer": 12.0}
    }
    
    results = {}
    
    for tf_name, tf_opts in timeframes.items():
        print(f"\nRunning backtest for timeframe: {tf_name}...")
        
        # Resample data
        if tf_name == "1m":
            nq_tf = nq_raw.copy()
            es_tf = es_raw.copy()
        else:
            nq_tf = resample_df(nq_raw, tf_opts["resample_rule"])
            es_tf = resample_df(es_raw, tf_opts["resample_rule"])
            
        tf_trades = []
        for day in unique_days:
            day_trades = run_analytics_on_df(nq_tf, es_tf, day, tf_opts["buffer"])
            tf_trades.extend(day_trades)
            
        # Compile stats
        total = len(tf_trades)
        wins = sum(1 for t in tf_trades if t["outcome"] == "WIN")
        losses = sum(1 for t in tf_trades if t["outcome"] == "LOSS")
        
        win_rate = (wins / total * 100) if total > 0 else 0.0
        
        pnl = 0.0
        for t in tf_trades:
            if t["exit_price"] is not None:
                if t["direction"] == "BUY":
                    pnl += (t["exit_price"] - t["entry_price"])
                else:
                    pnl += (t["entry_price"] - t["exit_price"])
                    
        results[tf_name] = {
            "total_trades": total,
            "wins": wins,
            "losses": losses,
            "win_rate": win_rate,
            "pnl": pnl
        }
        
    # Print comparison table
    print("\n=======================================================")
    print("      TIMEFRAME PERFORMANCE COMPARISON (LAST 7 DAYS)   ")
    print("=======================================================")
    print(f"{'TF':<8}{'Savdolar':<12}{'Win Rate':<14}{'Wins/Losses':<14}{'Jami PnL (Pts)':<12}")
    print("-------------------------------------------------------")
    for tf_name, stat in results.items():
        print(f"{tf_name:<8}{stat['total_trades']:<12}{stat['win_rate']:>6.2f}%       {stat['wins']}/{stat['losses']:<10}    {stat['pnl']:+8.2f} pts")
    print("=======================================================")

if __name__ == "__main__":
    main()
