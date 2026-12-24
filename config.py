import os
from dotenv import load_dotenv

load_dotenv()

TOP_N = int(os.getenv("TOP_N", "50"))
MIN_SCORE = int(os.getenv("MIN_SCORE", "80"))
SCAN_INTERVAL_SECONDS = int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "8"))

STARTING_CAPITAL_USDT = float(os.getenv("STARTING_CAPITAL_USDT", "1000"))
RISK_PER_TRADE_PCT = float(os.getenv("RISK_PER_TRADE_PCT", "0.005"))
DAILY_LOSS_LIMIT_PCT = float(os.getenv("DAILY_LOSS_LIMIT_PCT", "0.02"))

SPOT_BUDGET_USDT = float(os.getenv("SPOT_BUDGET_USDT", "600"))
FUTURES_BUDGET_USDT = float(os.getenv("FUTURES_BUDGET_USDT", "250"))
RESERVE_USDT = float(os.getenv("RESERVE_USDT", "150"))
MAX_POSITION_NOTIONAL_USDT = float(os.getenv("MAX_POSITION_NOTIONAL_USDT", "200"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
