import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from config import *
from market_data import get_top_symbols
from indicators import analyze
from market_data import get_top_symbols, get_klines, get_funding_rate
from risk_manager import build_trade_plan
from telegram_alerts import send_message
from storage import already_alerted, save_alert

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("analyst.log", encoding="utf-8")]
)
log = logging.getLogger("potelk-analyst")


def scan_one(market, symbol):
    try:
        interval_fast = get_klines(market, symbol, "15m", 160)
        interval_slow = get_klines(market, symbol, "1h", 240)
        if len(interval_fast) < 80 or len(interval_slow) < 210:
            return None

        # Use only fully closed candles; the last row may still be forming.
        fast = interval_fast.iloc[:-1].copy()
        slow = interval_slow.iloc[:-1].copy()
        if fast.empty or slow.empty:
            return None

        result = analyze(fast, slow, market)
        if not result:
            return None

        direction = result["direction"]
        if direction == "SHORT" and market == "SPOT":
            return None
        if result["score"] < MIN_SCORE:
            return None

        entry = float(fast["close"].iloc[-1])
        atr = float(result["atr"])
        plan = build_trade_plan(
            entry=entry, atr=atr, direction=direction,
            market=market, score=result["score"]
        )
        if not plan:
            return None

        candle_time = int(fast["open_time"].iloc[-1])
        funding = get_funding_rate(symbol) if market == "FUTURES" else None

        return {
            "market": market, "symbol": symbol, "direction": direction,
            "score": result["score"], "reasons": result["reasons"],
            "entry": entry, "stop": plan["stop"], "tp1": plan["tp1"],
            "tp2": plan["tp2"], "quantity": plan["quantity"],
            "risk_usdt": plan["risk_usdt"], "notional": plan["notional"],
            "funding": funding, "candle_time": candle_time,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as exc:
        log.debug("%s %s scan failed: %s", market, symbol, exc)
        return None


def format_alert(s):
    side = "ALIM / LONG" if s["direction"] == "LONG" else "SHORT"
    market_name = "SPOT" if s["market"] == "SPOT" else "USDⓈ-M FUTURES"
    reasons = "\n".join(f"• {x}" for x in s["reasons"])
    funding_line = ""
    if s["funding"] is not None:
        funding_line = f"\nFunding rate: {s['funding']:.5%}"
    return (
        f"🚨 POTELK AI CRYPTO ANALYST\n"
        f"{market_name} | {s['symbol']} | {side}\n"
        f"Sinyal puanı: {s['score']}/100\n\n"
        f"Giriş referansı: {s['entry']:.8g}\n"
        f"Stop-loss: {s['stop']:.8g}\n"
        f"Hedef 1: {s['tp1']:.8g}\n"
        f"Hedef 2: {s['tp2']:.8g}\n\n"
        f"Risk bütçesi: {s['risk_usdt']:.2f} USDT\n"
        f"Teorik miktar: {s['quantity']:.8g}\n"
        f"Pozisyon nominali: {s['notional']:.2f} USDT"
        f"{funding_line}\n\n"
        f"Analiz:\n{reasons}\n\n"
        f"Bu bir analiz sinyalidir; emir değildir. Girişten önce fiyatı, spread'i ve stop mesafesini yeniden kontrol et."
    )


def main():
    log.info("Potelk AI Crypto Analyst started. Public data only; no order permissions.")
    while True:
        cycle_start = time.time()
        try:
            spot_symbols = get_top_symbols("SPOT", TOP_N)
            futures_symbols = get_top_symbols("FUTURES", TOP_N)
            jobs = [("SPOT", s) for s in spot_symbols] + [("FUTURES", s) for s in futures_symbols]
            log.info("Scanning %d market-symbol combinations.", len(jobs))

            signals = []
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
                futures = [pool.submit(scan_one, market, symbol) for market, symbol in jobs]
                for future in as_completed(futures):
                    item = future.result()
                    if item:
                        signals.append(item)

            signals.sort(key=lambda x: x["score"], reverse=True)
            sent = 0
            for signal in signals:
                if already_alerted(signal["market"], signal["symbol"], signal["direction"], signal["candle_time"]):
                    continue
                message = format_alert(signal)
                send_message(message)
                save_alert(signal)
                sent += 1
                log.info("Signal: %s %s %s score=%s", signal["market"], signal["symbol"], signal["direction"], signal["score"])

            log.info("Cycle complete. Eligible=%d, new alerts=%d, elapsed=%.1fs",
                     len(signals), sent, time.time() - cycle_start)
        except Exception:
            log.exception("Scan cycle failed.")

        elapsed = time.time() - cycle_start
        time.sleep(max(10, SCAN_INTERVAL_SECONDS - elapsed))


if __name__ == "__main__":
    main()
