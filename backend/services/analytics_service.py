import datetime
import pandas as pd
import numpy as np
import pytz
from typing import Dict, List, Any

# Define NY Timezone
NY_TZ = pytz.timezone("America/New_York")

def analyze_day_data(
    nq_df: pd.DataFrame, 
    es_df: pd.DataFrame, 
    target_date_str: str, 
    timeframe: str = "1m",
    prev_nq_df: pd.DataFrame = None,
    prev_es_df: pd.DataFrame = None
) -> Dict[str, Any]:
    # Stop-loss buffer based on timeframe
    tf_buffers = {
        "1m": 2.0,
        "3m": 4.0,
        "5m": 6.0,
        "15m": 12.0,
        "1h": 24.0
    }
    sl_buffer = tf_buffers.get(timeframe, 2.0)
    """
    Analyzes historical 1m data for NQ and ES on a target date to find ICT levels,
    SMT, MSS, FVGs, and simulates Silver Bullet entries.
    All data inputs are localized to New York time.
    """
    response = {
        "symbol_nq": "NQ=F",
        "symbol_es": "ES=F",
        "date": target_date_str,
        "candles_nq": [],
        "candles_es": [],
        "levels_nq": {},
        "levels_es": {},
        "smt_divergence": [],
        "mss": [],
        "fvgs": [],
        "automated_trades": [],
        "news_events": [],
        "daily_bias": {}
    }

    if nq_df.empty or es_df.empty:
        return response

    # 1. Filter data for the target date (00:00 to 16:00 EST)
    # We also keep some padding before 00:00 if needed, but for now we look from 00:00 to 16:00
    day_nq = nq_df[nq_df.index.strftime("%Y-%m-%d") == target_date_str]
    day_es = es_df[es_df.index.strftime("%Y-%m-%d") == target_date_str]

    if day_nq.empty or day_es.empty:
        return response

    # Align indices (inner join) to match times exactly
    common_idx = day_nq.index.intersection(day_es.index)
    day_nq = day_nq.loc[common_idx]
    day_es = day_es.loc[common_idx]

    # Convert candles to serializable formats for frontend
    for idx, row in day_nq.iterrows():
        response["candles_nq"].append({
            "time": int(idx.timestamp()),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"])
        })
    for idx, row in day_es.iterrows():
        response["candles_es"].append({
            "time": int(idx.timestamp()),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"])
        })

    # 2. Identify Midnight Open Price (00:00 EST or first bar after)
    midnight_candles_nq = day_nq[day_nq.index.time >= datetime.time(0, 0)]
    if not midnight_candles_nq.empty:
        midnight_open_nq = float(midnight_candles_nq.iloc[0]["open"])
        midnight_time = midnight_candles_nq.index[0]
    else:
        midnight_open_nq = None
        midnight_time = None

    midnight_candles_es = day_es[day_es.index.time >= datetime.time(0, 0)]
    if not midnight_candles_es.empty:
        midnight_open_es = float(midnight_candles_es.iloc[0]["open"])
    else:
        midnight_open_es = None

    # 3. Identify Pre-Market High/Low (00:00 to 09:30 EST)
    pre_market_nq = day_nq[(day_nq.index.time >= datetime.time(0, 0)) & (day_nq.index.time < datetime.time(9, 30))]
    pre_market_es = day_es[(day_es.index.time >= datetime.time(0, 0)) & (day_es.index.time < datetime.time(9, 30))]

    pm_high_nq = float(pre_market_nq["high"].max()) if not pre_market_nq.empty else None
    pm_low_nq = float(pre_market_nq["low"].min()) if not pre_market_nq.empty else None

    pm_high_es = float(pre_market_es["high"].max()) if not pre_market_es.empty else None
    pm_low_es = float(pre_market_es["low"].min()) if not pre_market_es.empty else None

    # 4. Identify 09:30 AM Open
    market_candles_nq = day_nq[day_nq.index.time >= datetime.time(9, 30)]
    open_930_nq = float(market_candles_nq.iloc[0]["open"]) if not market_candles_nq.empty else None

    market_candles_es = day_es[day_es.index.time >= datetime.time(9, 30)]
    open_930_es = float(market_candles_es.iloc[0]["open"]) if not market_candles_es.empty else None

    # Calculate equilibrium (50%)
    eq_nq = (pm_high_nq + pm_low_nq) / 2 if (pm_high_nq and pm_low_nq) else None
    eq_es = (pm_high_es + pm_low_es) / 2 if (pm_high_es and pm_low_es) else None

    # Calculate PDH, PDL, and Asian Range for NQ and ES
    pdh_nq = None
    pdl_nq = None
    asian_high_nq = None
    asian_low_nq = None
    if prev_nq_df is not None and not prev_nq_df.empty:
        pdh_nq = float(prev_nq_df["high"].max())
        pdl_nq = float(prev_nq_df["low"].min())
        prev_asian_nq = prev_nq_df[prev_nq_df.index.time >= datetime.time(19, 0)]
        if not prev_asian_nq.empty:
            asian_high_nq = float(prev_asian_nq["high"].max())
            asian_low_nq = float(prev_asian_nq["low"].min())

    pdh_es = None
    pdl_es = None
    asian_high_es = None
    asian_low_es = None
    if prev_es_df is not None and not prev_es_df.empty:
        pdh_es = float(prev_es_df["high"].max())
        pdl_es = float(prev_es_df["low"].min())
        prev_asian_es = prev_es_df[prev_es_df.index.time >= datetime.time(19, 0)]
        if not prev_asian_es.empty:
            asian_high_es = float(prev_asian_es["high"].max())
            asian_low_es = float(prev_asian_es["low"].min())

    # Store levels
    response["levels_nq"] = {
        "midnight_open": midnight_open_nq,
        "premarket_high": pm_high_nq,
        "premarket_low": pm_low_nq,
        "open_930": open_930_nq,
        "equilibrium": eq_nq,
        "pdh": pdh_nq,
        "pdl": pdl_nq,
        "asian_high": asian_high_nq,
        "asian_low": asian_low_nq
    }
    response["levels_es"] = {
        "midnight_open": midnight_open_es,
        "premarket_high": pm_high_es,
        "premarket_low": pm_low_es,
        "open_930": open_930_es,
        "equilibrium": eq_es,
        "pdh": pdh_es,
        "pdl": pdl_es,
        "asian_high": asian_high_es,
        "asian_low": asian_low_es
    }

    # 5. SMT Divergence Scan (09:30 - 09:45 EST)
    # Check if NQ breaks pre-market high/low but ES does not, or vice versa
    sweep_window = day_nq[(day_nq.index.time >= datetime.time(9, 30)) & (day_nq.index.time <= datetime.time(9, 45))]
    for idx in sweep_window.index:
        nq_bar = day_nq.loc[idx]
        es_bar = day_es.loc[idx]

        # Bearish SMT (Liquidity Hunt at Highs)
        # NQ swept PM high, but ES didn't
        if pm_high_nq and pm_high_es:
            if (nq_bar["high"] > pm_high_nq) and (es_bar["high"] <= pm_high_es):
                response["smt_divergence"].append({
                    "time": int(idx.timestamp()),
                    "type": "BEARISH",
                    "description": "Bearish SMT: NQ swept pre-market high but ES did not.",
                    "nq_price": float(nq_bar["high"]),
                    "es_price": float(es_bar["high"])
                })
                break  # Record first occurrence for simplicity
            # ES swept PM high, but NQ didn't
            elif (es_bar["high"] > pm_high_es) and (nq_bar["high"] <= pm_high_nq):
                response["smt_divergence"].append({
                    "time": int(idx.timestamp()),
                    "type": "BEARISH",
                    "description": "Bearish SMT: ES swept pre-market high but NQ did not.",
                    "nq_price": float(nq_bar["high"]),
                    "es_price": float(es_bar["high"])
                })
                break

        # Bullish SMT (Liquidity Hunt at Lows)
        # NQ swept PM low, but ES didn't
        if pm_low_nq and pm_low_es:
            if (nq_bar["low"] < pm_low_nq) and (es_bar["low"] >= pm_low_es):
                response["smt_divergence"].append({
                    "time": int(idx.timestamp()),
                    "type": "BULLISH",
                    "description": "Bullish SMT: NQ swept pre-market low but ES did not.",
                    "nq_price": float(nq_bar["low"]),
                    "es_price": float(es_bar["low"])
                })
                break
            # ES swept PM low, but NQ didn't
            elif (es_bar["low"] < pm_low_es) and (nq_bar["low"] >= pm_low_nq):
                response["smt_divergence"].append({
                    "time": int(idx.timestamp()),
                    "type": "BULLISH",
                    "description": "Bullish SMT: ES swept pre-market low but NQ did not.",
                    "nq_price": float(nq_bar["low"]),
                    "es_price": float(es_bar["low"])
                })
                break

    # 6. Find Swing Highs & Swing Lows in NQ to identify MSS
    # Let's identify swing highs/lows in NQ chart between 09:30 and 10:00 AM
    morning_nq = day_nq[(day_nq.index.time >= datetime.time(9, 30)) & (day_nq.index.time <= datetime.time(10, 0))]
    
    # Detect the actual data interval to support hybrid 5m/1m historical data
    is_5m_data = False
    if len(day_nq) > 1:
        interval_mins = (day_nq.index[1] - day_nq.index[0]).total_seconds() / 60.0
        if 4.0 <= interval_mins <= 6.0:
            is_5m_data = True
            
    swing_check_size = 1 if is_5m_data else 2
    
    swing_highs = []
    swing_lows = []
    
    for i in range(swing_check_size, len(morning_nq) - swing_check_size):
        # Swing High
        if swing_check_size == 1:
            is_high = (morning_nq.iloc[i]["high"] > morning_nq.iloc[i-1]["high"] and
                       morning_nq.iloc[i]["high"] > morning_nq.iloc[i+1]["high"])
            is_low = (morning_nq.iloc[i]["low"] < morning_nq.iloc[i-1]["low"] and
                      morning_nq.iloc[i]["low"] < morning_nq.iloc[i+1]["low"])
        else:
            is_high = (morning_nq.iloc[i]["high"] > morning_nq.iloc[i-1]["high"] and
                       morning_nq.iloc[i]["high"] > morning_nq.iloc[i-2]["high"] and
                       morning_nq.iloc[i]["high"] > morning_nq.iloc[i+1]["high"] and
                       morning_nq.iloc[i]["high"] > morning_nq.iloc[i+2]["high"])
            is_low = (morning_nq.iloc[i]["low"] < morning_nq.iloc[i-1]["low"] and
                      morning_nq.iloc[i]["low"] < morning_nq.iloc[i-2]["low"] and
                      morning_nq.iloc[i]["low"] < morning_nq.iloc[i+1]["low"] and
                      morning_nq.iloc[i]["low"] < morning_nq.iloc[i+2]["low"])
                      
        if is_high:
            swing_highs.append({
                "time": morning_nq.index[i],
                "price": float(morning_nq.iloc[i]["high"])
            })
        if is_low:
            swing_lows.append({
                "time": morning_nq.index[i],
                "price": float(morning_nq.iloc[i]["low"])
            })

    # 7. Scan for MSS and FVGs (09:45 to 10:15 EST)
    mss_candidates = day_nq[(day_nq.index.time >= datetime.time(9, 45)) & (day_nq.index.time <= datetime.time(10, 15))]
    
    active_mss = None
    
    # Average bar body size for displacement verification
    bodies = (day_nq["close"] - day_nq["open"]).abs()
    avg_body = bodies.rolling(10).mean()

    for idx, row in mss_candidates.iterrows():
        # Check if we cross any swing high or swing low established before this timestamp
        close_price = row["close"]
        body_size = abs(row["close"] - row["open"])
        
        # We need strong displacement (body size larger than 1.2x average body for 1m, 1.0x for 5m)
        displacement_multiplier = 1.0 if is_5m_data else 1.2
        threshold_body = avg_body.loc[idx] * displacement_multiplier if not np.isnan(avg_body.loc[idx]) else 0.0
        
        # Bullish MSS: close breaks above a recent swing high (formed between 09:30 and now)
        recent_highs = [sh for sh in swing_highs if sh["time"] < idx]
        if recent_highs:
            highest_sh = max([sh["price"] for sh in recent_highs])
            if close_price > highest_sh and body_size > threshold_body:
                active_mss = {
                    "time": int(idx.timestamp()),
                    "type": "BULLISH",
                    "price": float(close_price),
                    "description": f"Bullish MSS: Price broke above swing high of {highest_sh} with displacement."
                }
                response["mss"].append(active_mss)
                break  # Record first shift

        # Bearish MSS: close breaks below a recent swing low
        recent_lows = [sl for sl in swing_lows if sl["time"] < idx]
        if recent_lows:
            lowest_sl = min([sl["price"] for sl in recent_lows])
            if close_price < lowest_sl and body_size > threshold_body:
                active_mss = {
                    "time": int(idx.timestamp()),
                    "type": "BEARISH",
                    "price": float(close_price),
                    "description": f"Bearish MSS: Price broke below swing low of {lowest_sl} with displacement."
                }
                response["mss"].append(active_mss)
                break

    # 8. Detect Fair Value Gaps (09:45 to 10:30 EST)
    fvg_candidates = day_nq[(day_nq.index.time >= datetime.time(9, 45)) & (day_nq.index.time <= datetime.time(10, 30))]
    
    detected_fvgs = []
    
    # FVG uses a 3-candle pattern (i-2, i-1, i)
    for i in range(2, len(fvg_candidates)):
        c0 = fvg_candidates.iloc[i-2]
        c1 = fvg_candidates.iloc[i-1]
        c2 = fvg_candidates.iloc[i]
        
        t0 = fvg_candidates.index[i-2]
        t1 = fvg_candidates.index[i-1]
        t2 = fvg_candidates.index[i]

        # Detect minimum FVG size: larger gaps on 5m data
        min_fvg_size = 2.0 if is_5m_data else 1.5
        
        # Bullish FVG: Low of candle 3 is greater than High of candle 1
        if c2["low"] > c0["high"]:
            gap_size = c2["low"] - c0["high"]
            # Filter out tiny gaps (e.g. less than min_fvg_size points on NQ)
            if gap_size > min_fvg_size:
                fvg = {
                    "time": int(t1.timestamp()),
                    "type": "BULLISH",
                    "top": float(c2["low"]),
                    "bottom": float(c0["high"]),
                    "candle_time": t1.strftime("%H:%M:%S"),
                    "status": "ACTIVE"
                }
                detected_fvgs.append(fvg)
                response["fvgs"].append(fvg)

        # Bearish FVG: High of candle 3 is less than Low of candle 1
        elif c2["high"] < c0["low"]:
            gap_size = c0["low"] - c2["high"]
            if gap_size > min_fvg_size:
                fvg = {
                    "time": int(t1.timestamp()),
                    "type": "BEARISH",
                    "top": float(c0["low"]),
                    "bottom": float(c2["high"]),
                    "candle_time": t1.strftime("%H:%M:%S"),
                    "status": "ACTIVE"
                }
                detected_fvgs.append(fvg)
                response["fvgs"].append(fvg)

    # 9. Silver Bullet Simulation (10:00 to 11:00 EST)
    # Look for entry setups triggered during the Silver Bullet hour
    sb_window = day_nq[(day_nq.index.time >= datetime.time(10, 0)) & (day_nq.index.time <= datetime.time(11, 0))]
    
    # We search for entry: price enters a FVG that was created near/before the Silver Bullet or during
    # To keep it high probability, we match FVG direction with MSS direction if MSS exists.
    trade_executed = False
    
    if active_mss and detected_fvgs:
        mss_type = active_mss["type"]
        # Filter FVGs in the direction of the Market Structure Shift
        matching_fvgs = [f for f in detected_fvgs if f["type"] == mss_type]
        
        # Scan bar-by-bar during the Silver Bullet hour
        for idx, row in sb_window.iterrows():
            if trade_executed:
                break
                
            for fvg in matching_fvgs:
                # Bullish Entry: price low touches or dips into the Bullish FVG
                if mss_type == "BULLISH" and fvg["status"] == "ACTIVE":
                    # Enforce Discount Rule: Buy entry must be below pre-market equilibrium
                    if eq_nq and fvg["top"] > eq_nq:
                        continue  # Skip FVG in Premium

                    if row["low"] <= fvg["top"] and row["high"] >= fvg["bottom"]:
                        # Enter BUY at the top of the FVG
                        entry_price = fvg["top"]
                        sl_price = fvg["bottom"] - sl_buffer  # SL below the FVG based on timeframe
                        risk = entry_price - sl_price
                        
                        # Guard against bad calculation
                        if risk <= 0:
                            continue
                            
                        tp_price = entry_price + (risk * 2.0)  # 1:2 R:R
                        
                        # Mark FVG as retested
                        fvg["status"] = "RETESTED"
                        
                        # Simulate trade exit using advanced simulation
                        sim_res = simulate_advanced_trade(
                            day_nq, idx, "NQ", "BUY", entry_price, sl_price, tp_price, contracts=2
                        )
                        
                        response["automated_trades"].append({
                            "asset": "NQ",
                            "direction": "BUY",
                            "entry_time": idx.strftime("%H:%M:%S"),
                            "entry_price": float(entry_price),
                            "sl_price": float(sl_price),
                            "tp_price": float(tp_price),
                            "exit_time": sim_res["exit_time"],
                            "exit_price": sim_res["exit_price"],
                            "outcome": sim_res["outcome"],
                            "contracts": 2,
                            "contract_size": "MINI",
                            "use_partials": True,
                            "tp1_price": sim_res["tp1_price"],
                            "commission_paid": sim_res["commission_paid"],
                            "slippage_points": sim_res["slippage_points"],
                            "pnl_usd": sim_res["pnl_usd"],
                            "notes": f"Auto Entry: Bullish SB Entry in Discount. Partials (TP1 at 1:1 R:R) & BE active. Stop order slippage: {sim_res['slippage_points']} pts."
                        })
                        trade_executed = True
                        break
                        
                # Bearish Entry: price high touches or rises into the Bearish FVG
                elif mss_type == "BEARISH" and fvg["status"] == "ACTIVE":
                    # Enforce Premium Rule: Sell entry must be above pre-market equilibrium
                    if eq_nq and fvg["bottom"] < eq_nq:
                        continue  # Skip FVG in Discount

                    if row["high"] >= fvg["bottom"] and row["low"] <= fvg["top"]:
                        # Enter SELL at the bottom of the FVG
                        entry_price = fvg["bottom"]
                        sl_price = fvg["top"] + sl_buffer  # SL above the FVG based on timeframe
                        risk = sl_price - entry_price
                        
                        if risk <= 0:
                            continue
                            
                        tp_price = entry_price - (risk * 2.0)  # 1:2 R:R
                        
                        fvg["status"] = "RETESTED"
                        
                        # Simulate trade exit using advanced simulation
                        sim_res = simulate_advanced_trade(
                             day_nq, idx, "NQ", "SELL", entry_price, sl_price, tp_price, contracts=2
                         )
                         
                        response["automated_trades"].append({
                             "asset": "NQ",
                             "direction": "SELL",
                             "entry_time": idx.strftime("%H:%M:%S"),
                             "entry_price": float(entry_price),
                             "sl_price": float(sl_price),
                             "tp_price": float(tp_price),
                             "exit_time": sim_res["exit_time"],
                             "exit_price": sim_res["exit_price"],
                             "outcome": sim_res["outcome"],
                             "contracts": 2,
                             "contract_size": "MINI",
                             "use_partials": True,
                             "tp1_price": sim_res["tp1_price"],
                             "commission_paid": sim_res["commission_paid"],
                             "slippage_points": sim_res["slippage_points"],
                             "pnl_usd": sim_res["pnl_usd"],
                             "notes": f"Auto Entry: Bearish SB Entry in Premium. Partials (TP1 at 1:1 R:R) & BE active. Stop order slippage: {sim_res['slippage_points']} pts."
                        })
                        trade_executed = True
                        break

    # 10. Generate mock Economic News for the date
    response["news_events"] = get_economic_news_for_date(target_date_str)

    # 11. Calculate Daily Bias based on Midnight Open, 9:30 Open, and SMT
    bias_direction = "NEUTRAL"
    bias_explanation = "Konsolidatsiya kutilmoqda. Narx pre-market davomida Midnight Open atrofida tebranmoqda."
    confidence = "LOW"

    if midnight_open_nq and open_930_nq:
        # Check if 9:30 Open is above Midnight Open
        above_midnight = open_930_nq > midnight_open_nq
        
        # Check SMT factors
        bullish_smt = any(s["type"] == "BULLISH" for s in response["smt_divergence"])
        bearish_smt = any(s["type"] == "BEARISH" for s in response["smt_divergence"])
        
        if above_midnight:
            if bullish_smt:
                bias_direction = "BULLISH"
                confidence = "STRONG"
                bias_explanation = "Kuchli Bullish Bias. Narx Midnight Open darajasidan yuqorida va Bullish SMT aniqlandi (yirik o'yinchilar pastki nuqtalarda sotib olishdi)."
            else:
                bias_direction = "BULLISH"
                confidence = "MODERATE"
                bias_explanation = "Mo'tadil Bullish Bias. Narx Midnight Open va pre-market o'rtacha qiymatidan yuqorida ochildi. Yuqoriga harakat ehtimoli bor."
        else:
            if bearish_smt:
                bias_direction = "BEARISH"
                confidence = "STRONG"
                bias_explanation = "Kuchli Bearish Bias. Narx Midnight Open darajasidan pastda va Bearish SMT aniqlandi (yirik o'yinchilar yuqoridan sotishni boshlashdi)."
            else:
                bias_direction = "BEARISH"
                confidence = "MODERATE"
                bias_explanation = "Mo'tadil Bearish Bias. Narx Midnight Open narxidan pastda savdo qilinmoqda, bu esa kunlik trendning pastga yo'naltirilganligini ko'rsatadi."

    response["daily_bias"] = {
        "bias": bias_direction,
        "confidence": confidence,
        "explanation": bias_explanation
    }

    return response

def get_economic_news_for_date(date_str: str) -> List[Dict[str, Any]]:
    # Parse date
    dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
    weekday = dt.weekday() # 0 = Monday, ..., 6 = Sunday
    day_num = dt.day
    
    events = []
    
    # Deterministic mock calendar
    # First Friday of the month is NFP
    if weekday == 4 and day_num <= 7:
        events.append({
            "time_str": "08:30:00",
            "name": "NFP (Non-Farm Payrolls)",
            "impact": "HIGH",
            "description": "Unemployment Rate & Jobs Report. Katta volatillik va slippage kutiladi."
        })
    # Wednesdays: CPI or FOMC
    elif weekday == 2:
        if 8 <= day_num <= 14:
            events.append({
                "time_str": "08:30:00",
                "name": "CPI Inflation Report",
                "impact": "HIGH",
                "description": "Iste'mol narxlari indeksi (inflyatsiya). Foiz stavkalariga ta'sir qiluvchi asosiy hisobot."
            })
        elif 15 <= day_num <= 22:
            events.append({
                "time_str": "14:00:00",
                "name": "FOMC Interest Rate Decision",
                "impact": "HIGH",
                "description": "Fed foiz stavkasi bo'yicha qarori. Bozorning uzoq muddatli yo'nalishini belgilaydi."
            })
            events.append({
                "time_str": "14:30:00",
                "name": "FOMC Press Conference",
                "impact": "HIGH",
                "description": "Fed raisi J.Powell chiqishi. Grafiklarda kuchli manipulyatsiyalar yuz beradi."
            })
    # Thursdays: Unemployment Claims
    elif weekday == 3:
        events.append({
            "time_str": "08:30:00",
            "name": "Unemployment Claims",
            "impact": "MEDIUM",
            "description": "Haftalik ishsizlik nafaqasini so'raganlar soni."
        })
    # Tuesdays: PPI
    elif weekday == 1 and 8 <= day_num <= 14:
        events.append({
            "time_str": "08:30:00",
            "name": "PPI Inflation Report",
            "impact": "HIGH",
            "description": "Ishlab chiqaruvchilar inflyatsiyasi indeksi."
        })

    # Return with timestamps
    ny_tz = pytz.timezone("America/New_York")
    response_events = []
    for e in events:
        try:
            h, m, s = map(int, e["time_str"].split(":"))
            event_dt = datetime.datetime.strptime(date_str, "%Y-%m-%d").replace(hour=h, minute=m, second=s)
            event_dt_localized = ny_tz.localize(event_dt)
            e["time"] = int(event_dt_localized.timestamp())
            response_events.append(e)
        except Exception as ex:
            print(f"Error parsing news time: {ex}")
            
    return response_events

def get_deterministic_slippage(asset: str, seed_str: str) -> float:
    """
    Deterministic slippage based on a hash of the seed string.
    This makes backtests reproducible across runs.
    seed_str should combine date + entry_time + asset for uniqueness.
    """
    import hashlib
    slippage_options_nq = [0.25, 0.50, 0.75, 1.00, 1.25, 1.50]
    slippage_options_es = [0.25, 0.50]
    options = slippage_options_nq if asset == "NQ" else slippage_options_es

    hash_val = int(hashlib.md5(seed_str.encode()).hexdigest(), 16)
    return options[hash_val % len(options)]

def simulate_advanced_trade(
    df: pd.DataFrame, 
    entry_time: pd.Timestamp, 
    asset: str,
    direction: str, 
    entry_price: float, 
    sl_price: float, 
    tp_price: float,
    contracts: int = 2
) -> dict:
    """
    Simulates a trade bar-by-bar with:
    - TP1 at 1:1 Risk-to-Reward (50% position closed)
    - Trailing remaining stop loss to breakeven
    - Commissions and deterministic stop-order slippage (seeded)
    - Capped at end of day
    """
    # Build a deterministic seed from trade parameters
    seed_base = f"{asset}_{direction}_{entry_price}_{entry_time}"
    
    post_entry = df[df.index > entry_time]
    
    # Intended parameters
    risk = abs(entry_price - sl_price)
    tp1_price = entry_price + risk if direction == "BUY" else entry_price - risk
    
    tp1_hit = False
    exit_time = None
    exit_price = None
    outcome = "PENDING"
    
    # Mini futures point values
    pt_value = 20.0 if asset == "NQ" else 50.0
    # Commissions: $2.40 per side per contract (round trip = $4.80 per contract)
    commission = 2.40 * 2.0 * contracts
    
    total_slippage = 0.0
    pnl_usd = 0.0
    
    trailing_sl = sl_price
    
    for idx, row in post_entry.iterrows():
        bar_high = float(row["high"])
        bar_low = float(row["low"])
        
        if not tp1_hit:
            # Check SL first
            if direction == "BUY":
                if bar_low <= trailing_sl:
                    slip = get_deterministic_slippage(asset, seed_base)
                    total_slippage += slip
                    slipped_exit = trailing_sl - slip
                    exit_price = slipped_exit
                    exit_time = idx.strftime("%H:%M:%S")
                    outcome = "LOSS"
                    
                    pnl_pts = (slipped_exit - entry_price) * contracts
                    pnl_usd = (pnl_pts * pt_value) - commission
                    break
                elif bar_high >= tp1_price:
                    tp1_hit = True
                    trailing_sl = entry_price
            else: # SELL
                if bar_high >= trailing_sl:
                    slip = get_deterministic_slippage(asset, seed_base)
                    total_slippage += slip
                    slipped_exit = trailing_sl + slip
                    exit_price = slipped_exit
                    exit_time = idx.strftime("%H:%M:%S")
                    outcome = "LOSS"
                    
                    pnl_pts = (entry_price - slipped_exit) * contracts
                    pnl_usd = (pnl_pts * pt_value) - commission
                    break
                elif bar_low <= tp1_price:
                    tp1_hit = True
                    trailing_sl = entry_price
        else:
            # TP1 was hit, now trailing SL is entry_price, checking for TP2 or trailing SL
            if direction == "BUY":
                if bar_low <= trailing_sl:
                    slip = get_deterministic_slippage(asset, seed_base)
                    total_slippage += slip
                    slipped_exit = trailing_sl - slip
                    exit_price = slipped_exit
                    exit_time = idx.strftime("%H:%M:%S")
                    
                    pnl_half_1 = (tp1_price - entry_price)
                    pnl_half_2 = (slipped_exit - entry_price)
                    pnl_pts = (pnl_half_1 * (contracts / 2)) + (pnl_half_2 * (contracts / 2))
                    pnl_usd = (pnl_pts * pt_value) - commission
                    outcome = "WIN" if pnl_usd > 0 else "LOSS"
                    break
                elif bar_high >= tp_price:
                    exit_price = tp_price
                    exit_time = idx.strftime("%H:%M:%S")
                    outcome = "WIN"
                    
                    pnl_half_1 = (tp1_price - entry_price)
                    pnl_half_2 = (tp_price - entry_price)
                    pnl_pts = (pnl_half_1 * (contracts / 2)) + (pnl_half_2 * (contracts / 2))
                    pnl_usd = (pnl_pts * pt_value) - commission
                    break
            else: # SELL
                if bar_high >= trailing_sl:
                    slip = get_deterministic_slippage(asset, seed_base)
                    total_slippage += slip
                    slipped_exit = trailing_sl + slip
                    exit_price = slipped_exit
                    exit_time = idx.strftime("%H:%M:%S")
                    
                    pnl_half_1 = (entry_price - tp1_price)
                    pnl_half_2 = (entry_price - slipped_exit)
                    pnl_pts = (pnl_half_1 * (contracts / 2)) + (pnl_half_2 * (contracts / 2))
                    pnl_usd = (pnl_pts * pt_value) - commission
                    outcome = "WIN" if pnl_usd > 0 else "LOSS"
                    break
                elif bar_low <= tp_price:
                    exit_price = tp_price
                    exit_time = idx.strftime("%H:%M:%S")
                    outcome = "WIN"
                    
                    pnl_half_1 = (entry_price - tp1_price)
                    pnl_half_2 = (entry_price - tp_price)
                    pnl_pts = (pnl_half_1 * (contracts / 2)) + (pnl_half_2 * (contracts / 2))
                    pnl_usd = (pnl_pts * pt_value) - commission
                    break
                    
    # End of day check (if still pending)
    if outcome == "PENDING" and not post_entry.empty:
        final_row = post_entry.iloc[-1]
        final_close = float(final_row["close"])
        exit_time = post_entry.index[-1].strftime("%H:%M:%S")
        
        slip = get_deterministic_slippage(asset, seed_base)
        total_slippage += slip
        
        if direction == "BUY":
            slipped_exit = final_close - slip
            exit_price = slipped_exit
            if not tp1_hit:
                pnl_pts = (slipped_exit - entry_price) * contracts
            else:
                pnl_half_1 = (tp1_price - entry_price)
                pnl_half_2 = (slipped_exit - entry_price)
                pnl_pts = (pnl_half_1 * (contracts / 2)) + (pnl_half_2 * (contracts / 2))
        else: # SELL
            slipped_exit = final_close + slip
            exit_price = slipped_exit
            if not tp1_hit:
                pnl_pts = (entry_price - slipped_exit) * contracts
            else:
                pnl_half_1 = (entry_price - tp1_price)
                pnl_half_2 = (entry_price - slipped_exit)
                pnl_pts = (pnl_half_1 * (contracts / 2)) + (pnl_half_2 * (contracts / 2))
                
        pnl_usd = (pnl_pts * pt_value) - commission
        outcome = "WIN" if pnl_usd > 0 else "LOSS"
        
    return {
        "exit_time": exit_time,
        "exit_price": float(exit_price) if exit_price else None,
        "outcome": outcome,
        "tp1_price": float(tp1_price),
        "commission_paid": round(commission, 2),
        "slippage_points": round(total_slippage, 2),
        "pnl_usd": round(pnl_usd, 2)
    }


