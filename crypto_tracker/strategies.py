from __future__ import annotations

import hashlib
from typing import Any

from crypto_tracker.prediction import classify_direction


STRATEGIES = {
    "classifier": "Classifier only",
    "momentum": "Momentum",
    "mean_reversion": "Mean reversion",
    "hold": "Hold",
    "random_baseline": "Random baseline",
}


class StrategyError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def normalize_strategy(strategy: str | None) -> str:
    normalized = (strategy or "classifier").strip().lower()
    if normalized not in STRATEGIES:
        raise StrategyError("Unknown strategy.")
    return normalized


def strategy_options() -> list[dict[str, str]]:
    return [{"id": strategy_id, "name": name} for strategy_id, name in STRATEGIES.items()]


def decide_direction(strategy: str, history: list[dict[str, Any]]) -> dict[str, Any]:
    strategy_id = normalize_strategy(strategy)
    prices = _prices(history)
    if strategy_id == "hold":
        return {"strategy": strategy_id, "direction": "hold", "confidence": 1.0}
    if len(prices) < 2:
        return {"strategy": strategy_id, "direction": "hold", "confidence": 0.0}
    if strategy_id == "classifier":
        prediction = classify_direction(history)
        if prediction["status"] != "ready":
            return {"strategy": strategy_id, "direction": "hold", "confidence": 0.0}
        return {"strategy": strategy_id, "direction": prediction["direction"], "confidence": prediction.get("confidence", 0.5)}
    if strategy_id == "momentum":
        direction = "up" if prices[-1] >= prices[-2] else "down"
        return {"strategy": strategy_id, "direction": direction, "confidence": 0.6}
    if strategy_id == "mean_reversion":
        window = prices[-5:]
        average = sum(window) / len(window)
        direction = "up" if prices[-1] < average else "down"
        return {"strategy": strategy_id, "direction": direction, "confidence": 0.55}
    if strategy_id == "random_baseline":
        seed = "|".join(str(point.get("fetched_at", index)) for index, point in enumerate(history[-3:]))
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
        return {"strategy": strategy_id, "direction": "up" if int(digest[:2], 16) % 2 == 0 else "down", "confidence": 0.5}
    raise StrategyError("Unknown strategy.")


def _prices(history: list[dict[str, Any]]) -> list[float]:
    prices: list[float] = []
    for point in history:
        try:
            price = float(point["price_usd"])
        except (KeyError, TypeError, ValueError):
            continue
        if price > 0:
            prices.append(price)
    return prices
