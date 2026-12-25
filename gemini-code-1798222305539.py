import time
from datetime import datetime
import pandas as pd
import yfinance as yf

# ==========================================
# SETTINGS (Apne hisaab se badlein)
# ==========================================
SYMBOL = "RELIANCE.NS"   # NSE stock (jaise TCS.NS, SBIN.NS, ^NSEI for Nifty)
INTERVAL = "5m"          # Timeframe (1m, 5m, 15m)
FAST_EMA = 9
SLOW_EMA = 21
QUANTITY = 10            # Kitne shares buy/sell karne hain
PAPER_TRADING = True     # False karne se pehle Broker API connect karein

# Current position track karne ke liye
position = None          # None, "LONG"
entry_price = 0.0

def get_live_data(symbol, interval):
    """Market ka latest data fetch karta hai"""
    df = yf.download(tickers=symbol, period="2d", interval=interval, progress=False)
    if df.empty:
        return None
    # Multi-index columns handle karna (yfinance latest versions)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

def check_signals(df):
    """EMA Crossover check karke BUY / SELL signal deta hai"""
    df["EMA_Fast"] = df["Close"].ewm(span=FAST_EMA, adjust=False).mean()
    df["EMA_Slow"] = df["Close"].ewm(span=SLOW_EMA, adjust=False).mean()

    prev = df.iloc[-2]
    curr = df.iloc[-1]

    # Bullish Crossover: Fast EMA ne Slow EMA ko niche se upar kaata
    if prev["EMA_Fast"] <= prev["EMA_Slow"] and curr["EMA_Fast"] > curr["EMA_Slow"]:
        return "BUY", float(curr["Close"])

    # Bearish Crossover: Fast EMA ne Slow EMA ko upar se niche kaata
    if prev["EMA_Fast"] >= prev["EMA_Slow"] and curr["EMA_Fast"] < curr["EMA_Slow"]:
        return "SELL", float(curr["Close"])

    return "HOLD", float(curr["Close"])

def place_order(action, symbol, qty, price):
    """Order execute karta hai (Paper ya Live)"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    if PAPER_TRADING:
        print(f"[{timestamp}] [PAPER TRADE] {action} {qty} x {symbol} @ Rs.{price:.2f}")
    else:
        # Yahan aap apne Broker API (Angel One SmartAPI / Zerodha Kite) ka order code dalenge
        print(f"[{timestamp}] [LIVE ORDER] {action} {qty} x {symbol} @ Rs.{price:.2f}")

def run_bot():
    global position, entry_price
    print(f"--- Algo Bot Started for {SYMBOL} | Paper Trading: {PAPER_TRADING} ---")

    while True:
        try:
            df = get_live_data(SYMBOL, INTERVAL)
            if df is not None and len(df) > SLOW_EMA:
                signal, ltp = check_signals(df)
                now = datetime.now().strftime("%H:%M:%S")
                print(f"[{now}] {SYMBOL} LTP: Rs.{ltp:.2f} | Signal: {signal} | Position: {position}")

                if signal == "BUY" and position is None:
                    place_order("BUY", SYMBOL, QUANTITY, ltp)
                    position = "LONG"
                    entry_price = ltp

                elif signal == "SELL" and position == "LONG":
                    pnl = (ltp - entry_price) * QUANTITY
                    place_order("SELL", SYMBOL, QUANTITY, ltp)
                    print(f"   -> Trade Closed! Profit/Loss: Rs.{pnl:.2f}")
                    position = None
                    entry_price = 0.0

            # Har 60 second mein market check karega
            time.sleep(60)

        except KeyboardInterrupt:
            print("\nBot stopped by user.")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(10)

if __name__ == "__main__":
    run_bot()