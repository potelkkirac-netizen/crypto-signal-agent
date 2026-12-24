import numpy as np
import pandas as pd


def ema(series, period):
    return series.ewm(span=period, adjust=False).mean()


def rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def atr(df, period=14):
    prev_close = df["close"].shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev_close).abs(),
        (df["low"] - prev_close).abs()
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1/period, adjust=False).mean()


def adx(df, period=14):
    up = df["high"].diff()
    down = -df["low"].diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=df.index)
    tr = atr(df, period)
    plus_di = 100 * plus_dm.ewm(alpha=1/period, adjust=False).mean() / tr.replace(0, np.nan)
    minus_di = 100 * minus_dm.ewm(alpha=1/period, adjust=False).mean() / tr.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1/period, adjust=False).mean()


def vwap(df, period=20):
    typical = (df["high"] + df["low"] + df["close"]) / 3
    pv = typical * df["volume"]
    return pv.rolling(period).sum() / df["volume"].rolling(period).sum().replace(0, np.nan)


def analyze(fast, slow, market):
    close = slow["close"]
    e20, e50, e200 = ema(close, 20), ema(close, 50), ema(close, 200)
    slow_rsi = rsi(close)
    macd_line = ema(close, 12) - ema(close, 26)
    signal_line = ema(macd_line, 9)
    hist = macd_line - signal_line
    trend_adx = adx(slow)

    f_rsi = rsi(fast["close"])
    f_vwap = vwap(fast)
    f_atr = atr(fast)
    vol_avg = fast["volume"].rolling(20).mean()

    values = [
        e20.iloc[-1], e50.iloc[-1], e200.iloc[-1], slow_rsi.iloc[-1],
        hist.iloc[-1], hist.iloc[-2], trend_adx.iloc[-1],
        f_rsi.iloc[-1], f_vwap.iloc[-1], f_atr.iloc[-1], vol_avg.iloc[-1]
    ]
    if any(pd.isna(x) for x in values):
        return None

    price = float(fast["close"].iloc[-1])
    volume_now = float(fast["volume"].iloc[-1])
    volume_mean = float(vol_avg.iloc[-1])
    atr_now = float(f_atr.iloc[-1])
    if price <= 0 or atr_now <= 0:
        return None

    # Evaluate both directions; Spot is filtered to LONG by caller.
    candidates = []
    for direction in ("LONG", "SHORT"):
        score = 0
        reasons = []

        if direction == "LONG":
            if e20.iloc[-1] > e50.iloc[-1] > e200.iloc[-1]:
                score += 25; reasons.append("1s EMA20 > EMA50 > EMA200: yükseliş trendi")
            if 50 <= slow_rsi.iloc[-1] <= 68 and f_rsi.iloc[-1] >= 50:
                score += 15; reasons.append("RSI momentum pozitif, aşırı alım bölgesinde değil")
            if hist.iloc[-1] > 0 and hist.iloc[-1] >= hist.iloc[-2]:
                score += 15; reasons.append("MACD histogramı pozitif ve güçleniyor")
            if volume_mean > 0 and volume_now >= 1.2 * volume_mean:
                score += 15; reasons.append("15d hacim, 20 mum ortalamasının en az 1,2 katı")
            if trend_adx.iloc[-1] >= 20:
                score += 10; reasons.append("ADX trend gücü 20 veya üzerinde")
            if price > f_vwap.iloc[-1]:
                score += 10; reasons.append("Fiyat VWAP üzerinde")
        else:
            if e20.iloc[-1] < e50.iloc[-1] < e200.iloc[-1]:
                score += 25; reasons.append("1s EMA20 < EMA50 < EMA200: düşüş trendi")
            if 32 <= slow_rsi.iloc[-1] <= 50 and f_rsi.iloc[-1] <= 50:
                score += 15; reasons.append("RSI momentum negatif, aşırı satım bölgesinde değil")
            if hist.iloc[-1] < 0 and hist.iloc[-1] <= hist.iloc[-2]:
                score += 15; reasons.append("MACD histogramı negatif ve zayıflıyor")
            if volume_mean > 0 and volume_now >= 1.2 * volume_mean:
                score += 15; reasons.append("15d hacim, 20 mum ortalamasının en az 1,2 katı")
            if trend_adx.iloc[-1] >= 20:
                score += 10; reasons.append("ADX trend gücü 20 veya üzerinde")
            if price < f_vwap.iloc[-1]:
                score += 10; reasons.append("Fiyat VWAP altında")

        # Volatility suitability: avoid extremely compressed or wildly expanded candles.
        atr_pct = atr_now / price * 100
        if 0.25 <= atr_pct <= 4.0:
            score += 10
            reasons.append(f"ATR volatilitesi uygun ({atr_pct:.2f}%)")

        candidates.append((score, direction, reasons))

    score, direction, reasons = max(candidates, key=lambda x: x[0])
    return {"score": int(score), "direction": direction, "reasons": reasons, "atr": atr_now}
