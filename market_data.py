import time
import requests
import pandas as pd

BYBIT_BASE = "https://api.bybit.com"
OKX_BASE = "https://www.okx.com"

EXCLUDED_BASES = {
    "USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "UST", "USTC"
}
LEVERAGED_SUFFIXES = ("UP", "DOWN", "BULL", "BEAR")


def _get_json(url, params=None):
    response = requests.get(
        url,
        params=params,
        headers={"User-Agent": "Potelk-Crypto-Signal-Agent/1.1"},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def _normalise_market(market):
    return "spot" if str(market).upper() == "SPOT" else "linear"


def _valid_symbol(symbol):
    if not symbol.endswith("USDT"):
        return False
    base = symbol[:-4]
    if not base or base in EXCLUDED_BASES:
        return False
    return not base.endswith(LEVERAGED_SUFFIXES)


def _bybit_tickers(category):
    data = _get_json(
        f"{BYBIT_BASE}/v5/market/tickers",
        {"category": category},
    )
    if data.get("retCode") != 0:
        raise RuntimeError(f"Bybit ticker error: {data.get('retMsg')}")
    return data["result"]["list"]


def _okx_tickers(market):
    inst_type = "SPOT" if market == "SPOT" else "SWAP"
    data = _get_json(
        f"{OKX_BASE}/api/v5/market/tickers",
        {"instType": inst_type},
    )
    if data.get("code") != "0":
        raise RuntimeError(f"OKX ticker error: {data.get('msg')}")
    return data["data"]


def get_top_symbols(market, limit=50):
    market = "SPOT" if str(market).upper() == "SPOT" else "FUTURES"
    category = _normalise_market(market)

    # Primary source: Bybit. Fallback source: OKX.
    try:
        rows = _bybit_tickers(category)
        eligible = []
        for item in rows:
            symbol = item.get("symbol", "")
            if not _valid_symbol(symbol):
                continue
            turnover = float(item.get("turnover24h") or 0)
            if turnover > 0:
                eligible.append((symbol, turnover))
        eligible.sort(key=lambda x: x[1], reverse=True)
        if eligible:
            return [symbol for symbol, _ in eligible[:limit]]
    except Exception as exc:
        print(f"Bybit {market} ticker failed; trying OKX: {exc}")

    rows = _okx_tickers(market)
    eligible = []
    for item in rows:
        inst_id = item.get("instId", "")
        if market == "SPOT":
            if not inst_id.endswith("-USDT"):
                continue
            symbol = inst_id.replace("-", "")
        else:
            if not inst_id.endswith("-USDT-SWAP"):
                continue
            symbol = inst_id.replace("-", "").replace("SWAP", "")
        if not _valid_symbol(symbol):
            continue
        turnover = float(item.get("volCcy24h") or item.get("vol24h") or 0)
        if turnover > 0:
            eligible.append((symbol, turnover))
    eligible.sort(key=lambda x: x[1], reverse=True)
    return [symbol for symbol, _ in eligible[:limit]]


def _bybit_klines(category, symbol, interval, limit):
    interval_map = {"15m": "15", "1h": "60", "4h": "240", "1d": "D"}
    bybit_interval = interval_map.get(interval, str(interval))
    data = _get_json(
        f"{BYBIT_BASE}/v5/market/kline",
        {
            "category": category,
            "symbol": symbol,
            "interval": bybit_interval,
            "limit": limit,
        },
    )
    if data.get("retCode") != 0:
        raise RuntimeError(f"Bybit kline error: {data.get('retMsg')}")
    rows = data["result"]["list"]
    # Bybit returns newest candle first.
    rows = list(reversed(rows))
    parsed = []
    for row in rows:
        parsed.append({
            "open_time": int(row[0]),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
            "quote_volume": float(row[6]),
            "close_time": int(row[0]),
            "trades": 0,
            "taker_buy_quote": 0.0,
            "ignore": 0.0,
        })
    return pd.DataFrame(parsed)


def _okx_bar(interval):
    return {"15m": "15m", "1h": "1H", "4h": "4H", "1d": "1D"}.get(interval, interval)


def _okx_klines(market, symbol, interval, limit):
    base = symbol[:-4]
    inst_id = f"{base}-USDT" if market == "SPOT" else f"{base}-USDT-SWAP"
    data = _get_json(
        f"{OKX_BASE}/api/v5/market/candles",
        {
            "instId": inst_id,
            "bar": _okx_bar(interval),
            "limit": min(int(limit), 300),
        },
    )
    if data.get("code") != "0":
        raise RuntimeError(f"OKX candle error: {data.get('msg')}")
    rows = list(reversed(data["data"]))
    parsed = []
    for row in rows:
        # OKX: ts, o, h, l, c, vol, volCcy, volCcyQuote, confirm
        parsed.append({
            "open_time": int(row[0]),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
            "quote_volume": float(row[7] or row[6] or 0),
            "close_time": int(row[0]),
            "trades": 0,
            "taker_buy_quote": 0.0,
            "ignore": 0.0,
        })
    return pd.DataFrame(parsed)


def get_klines(market, symbol, interval, limit=200):
    market = "SPOT" if str(market).upper() == "SPOT" else "FUTURES"
    category = _normalise_market(market)
    try:
        return _bybit_klines(category, symbol, interval, limit)
    except Exception as exc:
        print(f"Bybit candles failed for {symbol}; trying OKX: {exc}")
        return _okx_klines(market, symbol, interval, limit)


def get_funding_rate(symbol):
    # Funding rate is only relevant to perpetual futures.
    try:
        data = _get_json(
            f"{BYBIT_BASE}/v5/market/funding/history",
            {"category": "linear", "symbol": symbol, "limit": 1},
        )
        rows = data.get("result", {}).get("list", [])
        if data.get("retCode") == 0 and rows:
            return float(rows[0].get("fundingRate", 0))
    except Exception as exc:
        print(f"Bybit funding lookup failed for {symbol}: {exc}")

    try:
        base = symbol[:-4]
        data = _get_json(
            f"{OKX_BASE}/api/v5/public/funding-rate",
            {"instId": f"{base}-USDT-SWAP"},
        )
        rows = data.get("data", [])
        if data.get("code") == "0" and rows:
            return float(rows[0].get("fundingRate", 0))
    except Exception as exc:
        print(f"OKX funding lookup failed for {symbol}: {exc}")
    return None
