import requests
import time

TOKEN = "PASTE_YOUR_TELEGRAM_BOT_TOKEN_HERE"
URL = f"https://api.telegram.org/bot{TOKEN}"

last_update_id = None
last_alert_time = 0

# ----------------------------
# POSITIONS (SIMULATED TRADES)
# ----------------------------
positions = []

# ----------------------------
# TELEGRAM
# ----------------------------
def get_updates():
    global last_update_id

    params = {"timeout": 100}
    if last_update_id:
        params["offset"] = last_update_id + 1

    return requests.get(URL + "/getUpdates", params=params).json()


def send_message(chat_id, text):
    requests.post(URL + "/sendMessage", data={
        "chat_id": chat_id,
        "text": text
    })

# ----------------------------
# PRICE DATA
# ----------------------------
price_history = []


def get_price():
    try:
        data = requests.get("https://open.er-api.com/v6/latest/EUR", timeout=10).json()
        return float(data["rates"]["USD"])
    except:
        return None

# ----------------------------
# INDICATORS
# ----------------------------
def sma(data, period):
    if len(data) < period:
        return sum(data) / len(data)
    return sum(data[-period:]) / period


def rsi(data, period=14):
    if len(data) < period + 1:
        return 50

    gains = 0
    losses = 0

    for i in range(-period, 0):
        change = data[i] - data[i - 1]
        if change > 0:
            gains += change
        else:
            losses -= change

    avg_gain = gains / period
    avg_loss = losses / period

    if avg_loss == 0:
        return 100

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

# ----------------------------
# SIGNAL SCORE
# ----------------------------
def signal_score(price, ma20, ma50, rsi_val):
    score = 0

    if ma20 > ma50:
        score += 30
    else:
        score += 30

    if abs(ma20 - ma50) > 0.0005:
        score += 20

    if rsi_val < 30 or rsi_val > 70:
        score += 30
    elif 40 < rsi_val < 60:
        score += 10

    if price > ma20 and ma20 > ma50:
        score += 20
    elif price < ma20 and ma20 < ma50:
        score += 20

    return min(score, 100)

# ----------------------------
# RISK MANAGEMENT
# ----------------------------
def risk_management(price, direction):
    sl = 0.0020
    tp = 0.0040

    if direction == "BUY":
        return price - sl, price + tp
    else:
        return price + sl, price - tp

# ----------------------------
# AUTO TRADE EXECUTION
# ----------------------------
def open_trade(pair, direction, price, sl, tp, score):
    trade = {
        "pair": pair,
        "direction": direction,
        "entry": price,
        "sl": sl,
        "tp": tp,
        "score": score,
        "time": time.time()
    }
    positions.append(trade)
    return trade

# ----------------------------
# CHECK CLOSED TRADES
# ----------------------------
def check_positions(price, chat_id):
    global positions

    new_positions = []

    for trade in positions:

        if trade["direction"] == "BUY":
            if price >= trade["tp"]:
                send_message(chat_id, f"🎯 TAKE PROFIT HIT (BUY)\nProfit Trade: {trade}")
                continue
            elif price <= trade["sl"]:
                send_message(chat_id, f"🛑 STOP LOSS HIT (BUY)\nLoss Trade: {trade}")
                continue

        else:
            if price <= trade["tp"]:
                send_message(chat_id, f"🎯 TAKE PROFIT HIT (SELL)\nProfit Trade: {trade}")
                continue
            elif price >= trade["sl"]:
                send_message(chat_id, f"🛑 STOP LOSS HIT (SELL)\nLoss Trade: {trade}")
                continue

        new_positions.append(trade)

    positions = new_positions

# ----------------------------
# MAIN LOOP
# ----------------------------
print("AUTO TRADING BOT RUNNING...")

chat_id = None

while True:
    updates = get_updates()

    if "result" in updates:
        for update in updates["result"]:
            last_update_id = update["update_id"]

            if "message" in update:
                chat_id = update["message"]["chat"]["id"]
                text = update["message"].get("text", "")

                if text == "/start":
                    send_message(chat_id, "🤖 Auto Trading Bot Activated (SIM MODE)")

                if text == "/positions":
                    send_message(chat_id, f"Open Trades: {len(positions)}")

    price = get_price()

    if price and chat_id:
        price_history.append(price)

        if len(price_history) > 100:
            price_history.pop(0)

        if len(price_history) >= 50:

            ma20 = sma(price_history, 20)
            ma50 = sma(price_history, 50)
            rsi_val = rsi(price_history)

            score = signal_score(price, ma20, ma50, rsi_val)

            direction = "BUY" if ma20 > ma50 else "SELL"
            sl, tp = risk_management(price, direction)

            current_time = time.time()

            if score >= 80 and (current_time - last_alert_time) > 60:

                trade = open_trade("EURUSD", direction, price, sl, tp, score)

                send_message(
                    chat_id,
                    f"🚀 TRADE OPENED\n"
                    f"Pair: EURUSD\n"
                    f"Direction: {direction}\n"
                    f"Entry: {price:.5f}\n"
                    f"SL: {sl:.5f}\n"
                    f"TP: {tp:.5f}\n"
                    f"Score: {score}"
                )

                last_alert_time = current_time

        check_positions(price, chat_id)

    time.sleep(10
