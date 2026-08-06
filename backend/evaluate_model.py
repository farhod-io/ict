import sys
import os
import pandas as pd
import numpy as np

# Add parent directory to path so we can import backend packages
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal, Base, engine
from backend.services import data_service, analytics_service
from backend.config import settings

def run_evaluation():
    print("Evaluating Silver Bullet Model Performance (Last 30 Days if available)...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    try:
        # Step 1: Attempt to download 30d data to cache it
        print("Downloading NQ and ES 30-day 1m data...")
        # yfinance might restrict 1m data to 7 days, but let's try downloading 30d first.
        # If it fails, yfinance will automatically fall back or print a warning and we'll use whatever we get.
        data_service.fetch_and_cache_data(db, settings.NQ_SYMBOL, period="30d")
        data_service.fetch_and_cache_data(db, settings.ES_SYMBOL, period="30d")
        
        # Step 2: Get all available days in cache
        days = data_service.get_available_days(db, settings.NQ_SYMBOL)
        print(f"\nFound cached data for {len(days)} days: {days}")
        
        if not days:
            print("No cached days available for evaluation.")
            return

        all_trades = []
        days_analyzed = 0
        
        # Step 3: Run analytics on each day and collect automated trades
        for day_str in days:
            nq_df = data_service.get_db_candles_for_day(db, settings.NQ_SYMBOL, day_str)
            es_df = data_service.get_db_candles_for_day(db, settings.ES_SYMBOL, day_str)
            
            if nq_df.empty or es_df.empty:
                continue
                
            analysis = analytics_service.analyze_day_data(nq_df, es_df, day_str)
            trades = analysis.get("automated_trades", [])
            
            for t in trades:
                t["date"] = day_str
                all_trades.append(t)
            
            days_analyzed += 1

        print(f"\nAnalyzed {days_analyzed} days.")
        print(f"Total automated Silver Bullet trades triggered: {len(all_trades)}")
        
        if not all_trades:
            print("No automated trades were triggered during this period.")
            return
            
        # Step 4: Calculate performance metrics
        df_trades = pd.DataFrame(all_trades)
        
        wins = df_trades[df_trades["outcome"] == "WIN"]
        losses = df_trades[df_trades["outcome"] == "LOSS"]
        pendings = df_trades[df_trades["outcome"] == "PENDING"]
        
        total_closed = len(wins) + len(losses)
        win_rate = (len(wins) / total_closed * 100) if total_closed > 0 else 0
        
        # Calculate PnL in points
        # For NQ: Buy Profit = exit - entry, Sell Profit = entry - exit
        pnl_pts = []
        rrs = []
        for _, t in df_trades.iterrows():
            if t["exit_price"] is None:
                pnl_pts.append(0.0)
                continue
                
            entry = t["entry_price"]
            exit = t["exit_price"]
            sl = t["sl_price"]
            tp = t["tp_price"]
            
            risk = abs(entry - sl)
            reward = abs(tp - entry)
            if risk > 0:
                rrs.append(reward / risk)
                
            if t["direction"] == "BUY":
                pnl_pts.append(exit - entry)
            else:
                pnl_pts.append(entry - exit)
                
        df_trades["pnl_points"] = pnl_pts
        total_pnl = df_trades["pnl_points"].sum()
        avg_pnl = df_trades["pnl_points"].mean()
        
        avg_rr = np.mean(rrs) if rrs else 0
        
        print("\n==========================================")
        print("         SILVER BULLET MODEL REPORT        ")
        print("==========================================")
        print(f"Jami kunlar:            {days_analyzed}")
        print(f"Jami savdolar:          {len(df_trades)}")
        print(f"  - Yutuqlar (WIN):     {len(wins)}")
        print(f"  - Zararlar (LOSS):    {len(losses)}")
        print(f"  - Ochiq (PENDING):    {len(pendings)}")
        print(f"Win Rate:               {win_rate:.2f}%")
        print(f"O'rtacha R:R:           1 : {avg_rr:.2f}")
        print(f"Jami Natija (Punklar):  {total_pnl:+.2f} pts")
        print(f"O'rtacha Savdo PnL:     {avg_pnl:+.2f} pts")
        print("------------------------------------------")
        
        # Print trades details
        print("\nBatafsil Savdo Jurnali:")
        for _, t in df_trades.iterrows():
            print(f"- {t['date']} | {t['direction']} | Kirish: {t['entry_price']:.2f} | SL: {t['sl_price']:.2f} | TP: {t['tp_price']:.2f} | Natija: {t['outcome']} ({t['pnl_points']:+.2f} pts)")
            
    except Exception as e:
        print(f"Evaluation failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_evaluation()
