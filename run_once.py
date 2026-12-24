import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import TOP_N, MAX_WORKERS
from binance_data import get_top_symbols
from main import scan_one, format_alert
from telegram_alerts import send_message
from storage import already_alerted, save_alert

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("potelk-once")

def main():
    spot = get_top_symbols("SPOT", TOP_N)
    futures = get_top_symbols("FUTURES", TOP_N)
    jobs = [("SPOT", s) for s in spot] + [("FUTURES", s) for s in futures]

    signals = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        tasks = [pool.submit(scan_one, market, symbol) for market, symbol in jobs]
        for task in as_completed(tasks):
            result = task.result()
            if result:
                signals.append(result)

    signals.sort(key=lambda x: x["score"], reverse=True)

    for signal in signals:
        if already_alerted(
            signal["market"], signal["symbol"],
            signal["direction"], signal["candle_time"]
        ):
            continue

        send_message(format_alert(signal))
        save_alert(signal)
        log.info("Signal sent: %s %s", signal["symbol"], signal["score"])

    log.info("Scan completed. Signals found: %d", len(signals))

if __name__ == "__main__":
    main()
