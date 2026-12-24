import sqlite3
import json

DB = "signals.sqlite3"


def _connect():
    con = sqlite3.connect(DB)
    con.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            market TEXT, symbol TEXT, direction TEXT, score INTEGER,
            candle_time INTEGER, entry REAL, stop REAL, tp1 REAL, tp2 REAL,
            payload TEXT,
            UNIQUE(market, symbol, direction, candle_time)
        )
    """)
    return con


def already_alerted(market, symbol, direction, candle_time):
    with _connect() as con:
        row = con.execute(
            "SELECT 1 FROM alerts WHERE market=? AND symbol=? AND direction=? AND candle_time=?",
            (market, symbol, direction, candle_time)
        ).fetchone()
        return row is not None


def save_alert(signal):
    with _connect() as con:
        con.execute("""
            INSERT OR IGNORE INTO alerts
            (market, symbol, direction, score, candle_time, entry, stop, tp1, tp2, payload)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            signal["market"], signal["symbol"], signal["direction"],
            signal["score"], signal["candle_time"], signal["entry"],
            signal["stop"], signal["tp1"], signal["tp2"], json.dumps(signal)
        ))
