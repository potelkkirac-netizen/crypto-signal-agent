from config import (
    STARTING_CAPITAL_USDT, RISK_PER_TRADE_PCT,
    SPOT_BUDGET_USDT, FUTURES_BUDGET_USDT, MAX_POSITION_NOTIONAL_USDT
)


def build_trade_plan(entry, atr, direction, market, score):
    if entry <= 0 or atr <= 0:
        return None

    risk_usdt = STARTING_CAPITAL_USDT * RISK_PER_TRADE_PCT  # 5 USDT at 0.5%
    stop_distance = 1.5 * atr
    if stop_distance / entry > 0.04:
        return None  # skip excessively wide stops

    if direction == "LONG":
        stop = entry - stop_distance
        tp1 = entry + 2 * stop_distance
        tp2 = entry + 3 * stop_distance
    else:
        stop = entry + stop_distance
        tp1 = entry - 2 * stop_distance
        tp2 = entry - 3 * stop_distance

    qty_by_risk = risk_usdt / stop_distance
    budget = SPOT_BUDGET_USDT if market == "SPOT" else FUTURES_BUDGET_USDT
    max_notional = min(MAX_POSITION_NOTIONAL_USDT, budget)
    qty_by_budget = max_notional / entry
    quantity = min(qty_by_risk, qty_by_budget)
    notional = quantity * entry
    actual_risk = quantity * stop_distance

    if quantity <= 0 or notional < 10:
        return None

    return {
        "stop": stop, "tp1": tp1, "tp2": tp2,
        "quantity": quantity, "notional": notional,
        "risk_usdt": actual_risk
    }
