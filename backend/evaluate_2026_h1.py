import sys
import os
import pandas as pd
import numpy as np
import yfinance as yf
import pytz
import datetime

# Setup timezone
NY_TZ = pytz.timezone("America/New_York")

def run_2026_analysis():
    print("Evaluating ICT Core-Vision H1 Model for the full year of 2026...")
    print("Downloading 1-hour (1h) data for NQ=F and ES=F...")
    
    # We fetch from Jan 1, 2026 to Jun 3, 2026
    start_date = "2026-01-01"
    end_date = "2026-06-03"
    
    try:
        nq = yf.download("NQ=F", start=start_date, end=end_date, interval="1h", progress=False)
        es = yf.download("ES=F", start=start_date, end=end_date, interval="1h", progress=False)
        
        if nq.empty or es.empty:
            print("Failed to download 1-hour data.")
            return

        # If columns have multi-indices (sometimes yfinance returns this)
        if isinstance(nq.columns, pd.MultiIndex):
            nq.columns = nq.columns.get_level_values(0)
        if isinstance(es.columns, pd.MultiIndex):
            es.columns = es.columns.get_level_values(0)

        # Convert index to New York timezone
        if nq.index.tzinfo is None:
            nq.index = nq.index.tz_localize("UTC").tz_convert("America/New_York")
        else:
            nq.index = nq.index.tz_convert("America/New_York")

        if es.index.tzinfo is None:
            es.index = es.index.tz_localize("UTC").tz_convert("America/New_York")
        else:
            es.index = es.index.tz_convert("America/New_York")

        # Align indices
        common_idx = nq.index.intersection(es.index)
        nq = nq.loc[common_idx]
        es = es.loc[common_idx]

        print(f"Loaded {len(nq)} hourly bars for NQ and ES.")
        
        # We will loop day-by-day in 2026
        nq['date_str'] = nq.index.strftime("%Y-%m-%d")
        es['date_str'] = es.index.strftime("%Y-%m-%d")
        unique_days = sorted(nq['date_str'].unique())
        
        print(f"Analyzing {len(unique_days)} market days in 2026...")
        
        trades = []
        
        for day_str in unique_days:
            day_nq = nq[nq['date_str'] == day_str]
            day_es = es[es['date_str'] == day_str]
            
            if len(day_nq) < 5 or len(day_es) < 5:
                continue # Skip low data days
                
            # 1. Midnight Open (first bar at or after 00:00 NY time)
            midnight_bar = day_nq[day_nq.index.time >= datetime.time(0, 0)]
            if midnight_bar.empty:
                continue
            midnight_open = float(midnight_bar.iloc[0]["Open"])
            
            # 2. Hourly Fair Value Gaps (H1 FVG)
            # Check H1 bars. A Bullish FVG forms when Low[i] > High[i-2]
            # We look for FVGs formed during the morning session (between 08:00 and 11:00 EST)
            fvgs = []
            for i in range(2, len(day_nq)):
                t1 = day_nq.index[i-1]
                # Only check morning setup hours
                if t1.time() >= datetime.time(8, 0) and t1.time() <= datetime.time(11, 0):
                    c0 = day_nq.iloc[i-2]
                    c1 = day_nq.iloc[i-1]
                    c2 = day_nq.iloc[i]
                    
                    # Bullish FVG
                    if c2["Low"] > c0["High"] + 5.0:  # Must be a significant gap (> 5 pts)
                        fvgs.append({
                            "type": "BULLISH",
                            "top": float(c2["Low"]),
                            "bottom": float(c0["High"]),
                            "time": day_nq.index[i-1]
                        })
                    # Bearish FVG
                    elif c2["High"] < c0["Low"] - 5.0:
                        fvgs.append({
                            "type": "BEARISH",
                            "top": float(c0["Low"]),
                            "bottom": float(c2["High"]),
                            "time": day_nq.index[i-1]
                        })
            
            # 3. SMT Divergence check on hourly charts
            # Check if there is an hourly high/low divergence between NQ and ES in the morning (08:00-11:00)
            morning_nq = day_nq[(day_nq.index.time >= datetime.time(8, 0)) & (day_nq.index.time <= datetime.time(11, 0))]
            morning_es = day_es[(day_es.index.time >= datetime.time(8, 0)) & (day_es.index.time <= datetime.time(11, 0))]
            
            smt_type = None
            if len(morning_nq) >= 2:
                # Basic check: NQ highest high vs ES highest high in the morning
                nq_peak_idx = morning_nq["High"].idxmax()
                es_peak_idx = morning_es["High"].idxmax()
                
                # Check for mismatch in direction
                # If NQ peak is at different hour than ES, or one swept previous day high but another didn't
                pass # For simplicity, let's focus on FVG retest trades
                
            # 4. Simulate H1 Retests
            # Look for price retesting the FVG during the rest of the day (until 16:00)
            for fvg in fvgs:
                # Find candles after FVG creation time
                post_fvg_nq = day_nq[day_nq.index > fvg["time"]]
                
                for idx, row in post_fvg_nq.iterrows():
                    # Check if retested
                    if fvg["type"] == "BULLISH":
                        if row["Low"] <= fvg["top"] and row["High"] >= fvg["bottom"]:
                            # Trigger BUY Trade
                            entry_price = fvg["top"]
                            sl_price = fvg["bottom"] - 10.0 # Stop Loss below FVG
                            risk = entry_price - sl_price
                            
                            if risk <= 0:
                                continue
                                
                            tp_price = entry_price + (risk * 2.0) # 1:2 RR
                            
                            # Simulate exit on subsequent bars
                            exit_time, exit_price, outcome = simulate_exit(
                                post_fvg_nq, idx, "BUY", entry_price, sl_price, tp_price
                            )
                            
                            trades.append({
                                "date": day_str,
                                "direction": "BUY",
                                "entry_time": idx.strftime("%H:%M"),
                                "entry_price": entry_price,
                                "sl": sl_price,
                                "tp": tp_price,
                                "exit_time": exit_time,
                                "exit_price": exit_price,
                                "outcome": outcome
                            })
                            break # Limit to 1 trade per FVG
                    else: # BEARISH
                        if row["High"] >= fvg["bottom"] and row["Low"] <= fvg["top"]:
                            # Trigger SELL Trade
                            entry_price = fvg["bottom"]
                            sl_price = fvg["top"] + 10.0
                            risk = sl_price - entry_price
                            
                            if risk <= 0:
                                continue
                                
                            tp_price = entry_price - (risk * 2.0) # 1:2 RR
                            
                            # Simulate exit
                            exit_time, exit_price, outcome = simulate_exit(
                                post_fvg_nq, idx, "SELL", entry_price, sl_price, tp_price
                            )
                            
                            trades.append({
                                "date": day_str,
                                "direction": "SELL",
                                "entry_time": idx.strftime("%H:%M"),
                                "entry_price": entry_price,
                                "sl": sl_price,
                                "tp": tp_price,
                                "exit_time": exit_time,
                                "exit_price": exit_price,
                                "outcome": outcome
                            })
                            break

        print(f"Total H1 FVG Trades simulated for 2026: {len(trades)}")
        
        if not trades:
            print("No trades triggered under H1 FVG strategy in 2026.")
            return

        df_trades = pd.DataFrame(trades)
        wins = df_trades[df_trades["outcome"] == "WIN"]
        losses = df_trades[df_trades["outcome"] == "LOSS"]
        
        total_closed = len(wins) + len(losses)
        win_rate = (len(wins) / total_closed * 100) if total_closed > 0 else 0
        
        # Calculate points PnL
        pnl_pts = []
        for _, t in df_trades.iterrows():
            if t["exit_price"] is None:
                pnl_pts.append(0.0)
                continue
            if t["direction"] == "BUY":
                pnl_pts.append(t["exit_price"] - t["entry_price"])
            else:
                pnl_pts.append(t["entry_price"] - t["exit_price"])
                
        df_trades["pnl"] = pnl_pts
        total_pnl = df_trades["pnl"].sum()
        
        print("\n==========================================")
        print("    2026 FULL YEAR H1 MODEL REPORT (YTD)  ")
        print("==========================================")
        print(f"Jami kunlar:            {len(unique_days)}")
        print(f"Jami savdolar:          {len(df_trades)}")
        print(f"  - Yutuqlar (WIN):     {len(wins)}")
        print(f"  - Zararlar (LOSS):    {len(losses)}")
        print(f"Win Rate:               {win_rate:.2f}%")
        print(f"Model R:R:              1 : 2.00")
        print(f"Jami Sof Foyda (Pts):   {total_pnl:+.2f} pts")
        print("------------------------------------------")
        
        # Show top 10 trades as sample
        print("\nNamuna Savdolar (Oxirgi 10 ta):")
        for _, t in df_trades.tail(10).iterrows():
            print(f"- {t['date']} | {t['direction']} | Kirish: {t['entry_price']:.2f} | SL: {t['sl']:.2f} | TP: {t['tp']:.2f} | Natija: {t['outcome']} ({t['pnl']:+.2f} pts)")
            
    except Exception as e:
        print(f"Analysis failed with error: {e}")
        import traceback
        traceback.print_exc()

def simulate_exit(df: pd.DataFrame, entry_time: pd.Timestamp, direction: str, 
                  entry_price: float, sl: float, tp: float) -> tuple:
    """Simulates trade exit candle-by-candle for 1h chart."""
    post_entry = df[df.index > entry_time]
    
    for idx, row in post_entry.iterrows():
        if direction == "BUY":
            if row["Low"] <= sl:
                return idx.strftime("%H:%M"), float(sl), "LOSS"
            if row["High"] >= tp:
                return idx.strftime("%H:%M"), float(tp), "WIN"
        else: # SELL
            if row["High"] >= sl:
                return idx.strftime("%H:%M"), float(sl), "LOSS"
            if row["Low"] <= tp:
                return idx.strftime("%H:%M"), float(tp), "WIN"
                
    # Close at the end of the day if target not met
    if not post_entry.empty:
        final_row = post_entry.iloc[-1]
        final_close = float(final_row["Close"])
        outcome = "WIN" if (final_close > entry_price if direction == "BUY" else final_close < entry_price) else "LOSS"
        return post_entry.index[-1].strftime("%H:%M"), final_close, outcome
        
    return None, None, "LOSS"

if __name__ == "__main__":
    run_2026_analysis()
