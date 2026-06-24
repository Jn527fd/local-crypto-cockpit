from __future__ import annotations

import math
from typing import Any


MIN_LSTM_POINTS = 5
MIN_CLASSIFIER_POINTS = 3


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


def _returns(prices: list[float]) -> list[float]:
    return [(prices[index] - prices[index - 1]) / prices[index - 1] for index in range(1, len(prices))]


def _sigmoid(value: float) -> float:
    return 1 / (1 + math.exp(-value))


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def predict_lstm_price(history: list[dict[str, Any]]) -> dict[str, Any]:
    prices = _prices(history)
    if len(prices) < MIN_LSTM_POINTS:
        return {
            "status": "waiting",
            "model": "basic_lstm",
            "message": f"Need {MIN_LSTM_POINTS} price points",
            "available_points": len(prices),
            "required_points": MIN_LSTM_POINTS,
        }

    returns = _returns(prices)[-24:]
    mean_abs_return = sum(abs(value) for value in returns) / max(len(returns), 1)
    scale = max(mean_abs_return * 3, 0.0001)
    hidden = 0.0
    cell = 0.0

    for raw_return in returns:
        x_value = _clamp(raw_return / scale, -3.0, 3.0)
        forget_gate = _sigmoid(0.55 + 0.35 * hidden - 0.10 * x_value)
        input_gate = _sigmoid(0.20 + 0.60 * x_value + 0.20 * hidden)
        candidate = math.tanh(0.80 * x_value + 0.25 * hidden)
        cell = forget_gate * cell + input_gate * candidate
        output_gate = _sigmoid(0.10 + 0.45 * x_value + 0.25 * hidden)
        hidden = output_gate * math.tanh(cell)

    recent_momentum = sum(returns[-3:]) / min(3, len(returns))
    predicted_return = _clamp((hidden * mean_abs_return) + (recent_momentum * 0.60), -0.05, 0.05)
    predicted_price = prices[-1] * (1 + predicted_return)

    return {
        "status": "ready",
        "model": "basic_lstm",
        "predicted_price_usd": round(predicted_price, 8),
        "predicted_change_percent": round(predicted_return * 100, 6),
        "input_points": len(prices),
    }


def classify_direction(history: list[dict[str, Any]]) -> dict[str, Any]:
    prices = _prices(history)
    if len(prices) < MIN_CLASSIFIER_POINTS:
        return {
            "status": "waiting",
            "model": "momentum_classifier",
            "message": f"Need {MIN_CLASSIFIER_POINTS} price points",
            "available_points": len(prices),
            "required_points": MIN_CLASSIFIER_POINTS,
        }

    returns = _returns(prices)
    recent_returns = returns[-5:]
    weighted_score = 0.0
    total_weight = 0.0
    for index, value in enumerate(recent_returns, start=1):
        weighted_score += value * index
        total_weight += index

    score = weighted_score / total_weight
    average_abs_return = sum(abs(value) for value in recent_returns) / len(recent_returns)
    confidence = 0.5
    if average_abs_return > 0:
        confidence += min(abs(score) / (average_abs_return * 2), 0.45)

    return {
        "status": "ready",
        "model": "momentum_classifier",
        "direction": "up" if score >= 0 else "down",
        "confidence": round(confidence, 4),
        "score": round(score, 8),
        "input_points": len(prices),
    }
