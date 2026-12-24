import requests
import pandas as pd

SPOT_BASE = "https://data-api.binance.vision"
FUTURES_BASE = "https://fapi.binance.com"

EXCLUDED_BASES = {
    "USDC", "FDUSD", "TUSD", "USDP", "DAI", "USDE", "EUR", "TRY",
    "BUSD", "UST", "USTC"
}
LEVERAGED_SUFFIXES = ("UP", "DOWN", "BULL", "BEAR")


def _get(url, params=None):
    response = requests.get(url, params=params, timeout=15,
                            headers={"User-Agent": "PotelkAIAnalyst/1.0"})
    response.raise_for_status()
    return response.json()


def get_top_symbols(market, limit=50):
    if market == "SPOT":
        data = _get(f"{SPOT_BASE}/api/v3/ticker/24hr")
    else:
        data = _get(f"{FUTURES_BASE}/fapi/v1/ticker/24hr")

    eligible = []
    for item in data:
        symbol = item.get("symbol", "")
        if not symbol.endswith("USDT"):
            continue
        base = symbol[:-4]
        if base in EXCLUDED_BASES or base.endswith(LEVERAGED_SUFFIXES):
            continue
        try:
            quote_volume = float(item.get("quoteVolume", 0))
            last_price = float(item.get("lastPrice", 0))
        except (TypeError, ValueError):
            continue
        if quote_volume <= 0 or last_price <= 0:
            continue
        eligible.append((symbol, quote_volume))

    eligible.sort(key=lambda x: x[1], reverse=True)
    return [symbol for symbol, _ in eligible[:limit]]


def get_klines(market, symbol, interval, limit):
    if market == "SPOT":
        url = f"{SPOT_BASE}/api/v3/klines"
    else:
        url = f"{FUTURES_BASE}/fapi/v1/klines"
    raw = _get(url, {"symbol": symbol, "interval": interval, "limit": limit})
    columns = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore"
    ]
    df = pd.DataFrame(raw, columns=columns)
    for col in ["open", "high", "low", "close", "volume", "quote_volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["open_time"] = pd.to_numeric(df["open_time"], errors="coerce").astype("int64")
    return df


def get_funding_rate(symbol):
    try:
        data = _get(f"{FUTURES_BASE}/fapi/v1/premiumIndex", {"symbol": symbol})
        return float(data.get("lastFundingRate", 0))
    except Exception:
        return None
