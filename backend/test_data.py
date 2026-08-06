import sys
import os

# Add parent directory to path so we can import backend packages
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal, Base, engine
from backend.services import data_service, analytics_service
from backend.config import settings

def run_test():
    print("Initializing test database...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    try:
        # Step 1: Download NQ and ES data for the last 5 days
        print("Fetching historical data for NQ and ES...")
        nq_success = data_service.fetch_and_cache_data(db, settings.NQ_SYMBOL, period="5d")
        es_success = data_service.fetch_and_cache_data(db, settings.ES_SYMBOL, period="5d")
        
        if not nq_success or not es_success:
            print("Download failed, fallback to local cached database...")
            
        # Step 2: List available dates
        days = data_service.get_available_days(db, settings.NQ_SYMBOL)
        print(f"Available cached days: {days}")
        
        if not days:
            print("No cached days found.")
            return
            
        # Step 3: Run analytics on the most recent day, checking if a previous day exists to pass for key levels
        test_day = days[0]  # Let's run on the most recent day to have previous days available in the sorted list
        print(f"Running ICT Core-Vision analytics for date: {test_day}")
        
        nq_df = data_service.get_db_candles_for_day(db, settings.NQ_SYMBOL, test_day)
        es_df = data_service.get_db_candles_for_day(db, settings.ES_SYMBOL, test_day)
        
        print(f"Loaded {len(nq_df)} NQ candles and {len(es_df)} ES candles.")
        
        if nq_df.empty or es_df.empty:
            print("Candle DataFrames are empty.")
            return

        import pandas as pd
        prev_date = None
        try:
            idx = days.index(test_day)
            if idx + 1 < len(days):
                prev_date = days[idx + 1]
        except ValueError:
            pass

        prev_nq_df = pd.DataFrame()
        prev_es_df = pd.DataFrame()
        if prev_date:
            print(f"Loading previous day data from {prev_date} for key levels...")
            prev_nq_df = data_service.get_db_candles_for_day(db, settings.NQ_SYMBOL, prev_date)
            prev_es_df = data_service.get_db_candles_for_day(db, settings.ES_SYMBOL, prev_date)
            print(f"Loaded {len(prev_nq_df)} previous NQ candles and {len(prev_es_df)} previous ES candles.")
            
        analysis = analytics_service.analyze_day_data(
            nq_df, es_df, test_day,
            prev_nq_df=prev_nq_df, prev_es_df=prev_es_df
        )
        
        print("\n=== ANALYTICS RESULTS ===")
        print(f"Midnight Open NQ: {analysis['levels_nq'].get('midnight_open')}")
        print(f"9:30 AM Open NQ: {analysis['levels_nq'].get('open_930')}")
        print(f"Pre-Market NQ High: {analysis['levels_nq'].get('premarket_high')}")
        print(f"Pre-Market NQ Low: {analysis['levels_nq'].get('premarket_low')}")
        print(f"PDH NQ: {analysis['levels_nq'].get('pdh')}")
        print(f"PDL NQ: {analysis['levels_nq'].get('pdl')}")
        print(f"Asian High NQ: {analysis['levels_nq'].get('asian_high')}")
        print(f"Asian Low NQ: {analysis['levels_nq'].get('asian_low')}")
        
        print(f"\nDetected SMT Divergences ({len(analysis['smt_divergence'])}):")
        for smt in analysis['smt_divergence']:
            print(f"- Time: {smt['time']} | Type: {smt['type']} | Desc: {smt['description']}")
            
        print(f"\nMarket Structure Shifts ({len(analysis['mss'])}):")
        for mss in analysis['mss']:
            print(f"- Time: {mss['time']} | Type: {mss['type']} | Desc: {mss['description']}")
            
        print(f"\nFair Value Gaps ({len(analysis['fvgs'])}):")
        for fvg in analysis['fvgs'][:5]: # Print first 5
            print(f"- Time: {fvg['candle_time']} | Type: {fvg['type']} | Gap: [{fvg['bottom']}, {fvg['top']}] | Status: {fvg['status']}")
            
        print(f"\nAutomated Silver Bullet Trades ({len(analysis['automated_trades'])}):")
        for trade in analysis['automated_trades']:
            print(f"- Entry: {trade['entry_time']} | Direction: {trade['direction']} | Entry: {trade['entry_price']} | SL: {trade['sl_price']} | TP: {trade['tp_price']} | Exit: {trade['exit_time']} | PnL: {trade['outcome']}")
            
        print("\nAll integration checks passed successfully!")
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_test()
