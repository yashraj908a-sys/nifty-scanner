import requests
from datetime import datetime
import time

# ==========================================
# 🔐 DHAN CREDENTIALS
# ==========================================
CLIENT_ID = "1102059976"
ACCESS_TOKEN = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzUxMiJ9.eyJpc3MiOiJkaGFuIiwicGFydG5lcklkIjoiIiwiZXhwIjoxNzcyNjA1NzQxLCJpYXQiOjE3NzI1MTkzNDEsInRva2VuQ29uc3VtZXJUeXBlIjoiU0VMRiIsIndlYmhvb2tVcmwiOiIiLCJkaGFuQ2xpZW50SWQiOiIxMTAyMDU5OTc2In0.q6-LuBu7CN4gAtSlzUbw3mRF6H_SY2cHgvR74-JzUhojIIx_4JjEamMuH3qTLRytyXeHsyCuFWGv5FHLtxQjiw"

# ==========================================
# 📲 TELEGRAM SETTINGS
# ==========================================
BOT_TOKEN = "8317565722:AAG4khQGRKEx37IcdXIFIo_4Iqpi2jT-Vog"
CHAT_ID = "5733670297"

# ==========================================
# 📌 SETTINGS
# ==========================================
GAP_PERCENT = 0.10
CANDLE_PERCENT = 0.99
BULLISH_THRESHOLD = 30
RUN_HOUR = 9
RUN_MINUTE = 20

# ==========================================
# 📊 SAMPLE STOCK LIST (ADD FULL LIST)
# ==========================================
nifty50 = [
    {"symbol": "RELIANCE", "security_id": "2885"},
    {"symbol": "TCS", "security_id": "11536"},
]

nifty100 = nifty50  # Replace with full Nifty100

# ==========================================
# 📲 TELEGRAM FUNCTION
# ==========================================
def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }

    requests.post(url, data=payload)


# ==========================================
# ⏳ WAIT UNTIL 9:20
# ==========================================
def wait_until_target_time():
    print("⏳ Waiting for 9:20 AM...")
    while True:
        now = datetime.now()
        if now.hour == RUN_HOUR and now.minute >= RUN_MINUTE:
            print("⏰ 9:20 Reached")
            break
        time.sleep(10)


# ==========================================
# 📡 LTP API
# ==========================================
def get_ltp_batch(security_ids):
    url = "https://api.dhan.co/v2/marketfeed/ltp"

    headers = {
        "access-token": ACCESS_TOKEN,
        "client-id": CLIENT_ID,
        "Content-Type": "application/json"
    }

    payload = {
        "IDX_I": [],
        "NSE_EQ": security_ids,
        "NSE_FNO": [],
        "BSE_EQ": []
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code == 200:
        return response.json()
    return None


# ==========================================
# 📡 5-MIN CANDLE
# ==========================================
def get_first_5min_candle(security_id):
    url = "https://api.dhan.co/v2/charts/intraday"

    headers = {
        "access-token": ACCESS_TOKEN,
        "client-id": CLIENT_ID,
        "Content-Type": "application/json"
    }

    today = datetime.now().strftime("%Y-%m-%d")

    payload = {
        "securityId": security_id,
        "exchangeSegment": "NSE_EQ",
        "instrument": "EQUITY",
        "interval": "5",
        "fromDate": today,
        "toDate": today
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code == 200:
        data = response.json()
        try:
            return data["data"][0]
        except:
            return None
    return None


# ==========================================
# 📊 MARKET BREADTH
# ==========================================
def check_market_bullish():
    security_ids = [stock["security_id"] for stock in nifty50]
    data = get_ltp_batch(security_ids)

    positive_count = 0

    if data:
        market_data = data["data"]["NSE_EQ"]

        for stock in nifty50:
            sid = stock["security_id"]
            try:
                ltp = market_data[sid]["lastPrice"]
                prev_close = market_data[sid]["previousClose"]

                if ltp > prev_close:
                    positive_count += 1
            except:
                continue

    return positive_count >= BULLISH_THRESHOLD


# ==========================================
# 🔎 GAP + SMALL CANDLE SCAN
# ==========================================
def scan_stocks():
    security_ids = [stock["security_id"] for stock in nifty100]
    ltp_data = get_ltp_batch(security_ids)

    qualified = []

    if ltp_data:
        market_data = ltp_data["data"]["NSE_EQ"]

        for stock in nifty100:
            sid = stock["security_id"]

            try:
                open_price = market_data[sid]["open"]
                prev_close = market_data[sid]["previousClose"]

                gap_percent = ((open_price - prev_close) / prev_close) * 100

                if gap_percent > GAP_PERCENT:

                    candle = get_first_5min_candle(sid)

                    if candle:
                        high = candle["high"]
                        low = candle["low"]

                        candle_percent = ((high - low) / open_price) * 100

                        if candle_percent < CANDLE_PERCENT:
                            qualified.append({
                                "symbol": stock["symbol"],
                                "gap": round(gap_percent, 2),
                                "candle": round(candle_percent, 2)
                            })

            except:
                continue

    return qualified


# ==========================================
# 🚀 MAIN EXECUTION
# ==========================================
wait_until_target_time()

if check_market_bullish():

    stocks = scan_stocks()

    if stocks:
        message = "📊 *Market Bullish*\n\n"
        message += f"🔥 *Qualified Stocks ({len(stocks)})*\n\n"

        for s in stocks:
            message += f"• {s['symbol']}\n"
            message += f"   Gap: {s['gap']}%\n"
            message += f"   5m Candle: {s['candle']}%\n\n"

    else:
        message = "📊 *Market Bullish*\n\n❌ No Stocks Qualified"

else:
    message = "❌ *Market Not Bullish*\nNo Buy Trades Today"

send_telegram_message(message)

print("✅ Telegram Alert Sent")
