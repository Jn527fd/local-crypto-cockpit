from __future__ import annotations

from typing import Any

from crypto_tracker.strategies import decide_direction, normalize_strategy


class BacktestError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def run_backtest(
    history: list[dict[str, Any]],
    starting_cash: float = 10000,
    starting_coins: float = 0,
    lookback: int = 5,
    strategy: str = "classifier",
) -> dict[str, Any]:
    points = _clean_points(history)
    strategy_id = normalize_strategy(strategy)
    if lookback < 2:
        raise BacktestError("Backtest lookback must be at least 2.")
    if len(points) <= lookback + 1:
        raise BacktestError(f"Need at least {lookback + 2} price points for backtesting.")

    cash = _non_negative_float(starting_cash, "Starting cash")
    coins = _non_negative_float(starting_coins, "Starting coins")
    initial_value = cash + coins * points[lookback]["price_usd"]
    peak_value = initial_value
    max_drawdown = 0.0
    correct = 0
    evaluated = 0
    trades = 0
    trade_log: list[dict[str, Any]] = []

    for index in range(lookback, len(points) - 1):
        available_history = points[: index + 1]
        current_price = points[index]["price_usd"]
        next_price = points[index + 1]["price_usd"]
        prediction = decide_direction(strategy_id, available_history)
        if prediction["direction"] == "hold":
            continue

        direction = prediction["direction"]
        actual_direction = "up" if next_price >= current_price else "down"
        is_correct = direction == actual_direction
        correct += 1 if is_correct else 0
        evaluated += 1

        action = "hold"
        if direction == "up" and cash > 0:
            spend = cash * 0.25
            cash -= spend
            coins += spend / current_price
            trades += 1
            action = "buy"
        elif direction == "down" and coins > 0:
            sell_coins = coins * 0.25
            coins -= sell_coins
            cash += sell_coins * current_price
            trades += 1
            action = "sell"

        value = cash + coins * next_price
        peak_value = max(peak_value, value)
        if peak_value > 0:
            max_drawdown = max(max_drawdown, (peak_value - value) / peak_value)

        trade_log.append(
            {
                "timestamp": points[index]["fetched_at"],
                "direction": direction,
                "actual_direction": actual_direction,
                "correct": is_correct,
                "action": action,
                "price_usd": current_price,
                "value": round(value, 2),
            }
        )

    final_price = points[-1]["price_usd"]
    final_value = cash + coins * final_price
    return {
        "points": len(points),
        "evaluated_predictions": evaluated,
        "correct_predictions": correct,
        "win_rate": round(correct / evaluated, 4) if evaluated else None,
        "trades": trades,
        "starting_value": round(initial_value, 2),
        "final_value": round(final_value, 2),
        "profit_loss": round(final_value - initial_value, 2),
        "max_drawdown": round(max_drawdown, 4),
        "cash": round(cash, 2),
        "coins": round(coins, 8),
        "strategy": strategy_id,
        "recent_trades": trade_log[-8:][::-1],
    }


def _clean_points(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for point in history:
        try:
            price = float(point["price_usd"])
        except (KeyError, TypeError, ValueError):
            continue
        if price <= 0:
            continue
        points.append({**point, "price_usd": price})
    return points


def _non_negative_float(value: float, label: str) -> float:
    converted = float(value)
    if converted < 0:
        raise BacktestError(f"{label} cannot be negative.")
    return converted
