from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from crypto_tracker.price_service import normalize_coin_id


RANGE_LABELS = {
    "live": "Live",
    "1h": "1H",
    "1d": "1D",
    "7d": "7D",
    "30d": "30D",
}


def build_market_briefing(
    coin_id: str,
    range_name: str,
    history: list[dict[str, Any]],
    prediction_metrics: dict[str, Any] | None = None,
    alert_events: list[dict[str, Any]] | None = None,
    generated_at: str | None = None,
) -> dict[str, Any]:
    normalized_coin_id = normalize_coin_id(coin_id)
    normalized_range = range_name.strip().lower()
    timestamp = generated_at or datetime.now(timezone.utc).isoformat()
    points = [_normalized_point(point) for point in history if point.get("price_usd") is not None]
    title = _coin_title(normalized_coin_id)

    if not points:
        return {
            "coin": normalized_coin_id,
            "range": normalized_range,
            "generated_at": timestamp,
            "latest_point_id": None,
            "status": "waiting",
            "headline": f"{title} briefing is waiting for local price data.",
            "sections": {
                "price": "No local price points are available for the selected range.",
                "trend": "Trend is unavailable until at least two local price points are stored.",
                "risk": "Risk is unknown because the local range is empty.",
                "alerts": "No unacknowledged alert events are stored.",
                "model_confidence": "Model confidence is waiting for ready classifier predictions.",
            },
            "metrics": _empty_metrics(),
        }

    latest = points[-1]
    first = points[0]
    latest_price = float(latest["price_usd"])
    first_price = float(first["price_usd"])
    price_change = latest_price - first_price
    change_percent = (price_change / first_price) * 100 if first_price > 0 and len(points) > 1 else 0.0
    prices = [float(point["price_usd"]) for point in points]
    min_price = min(prices)
    max_price = max(prices)
    range_percent = ((max_price - min_price) / first_price) * 100 if first_price > 0 else 0.0

    sections = {
        "price": _price_section(title, latest_price, change_percent, normalized_range, len(points)),
        "trend": _trend_section(first_price, latest_price, change_percent, len(points)),
        "risk": _risk_section(first_price, min_price, max_price, range_percent),
        "alerts": _alerts_section(alert_events or []),
        "model_confidence": _model_confidence_section(prediction_metrics or {}),
    }
    direction = "higher" if change_percent > 0 else "lower" if change_percent < 0 else "flat"
    return {
        "coin": normalized_coin_id,
        "range": normalized_range,
        "generated_at": timestamp,
        "latest_point_id": str(latest["fetched_at"]),
        "status": "ready",
        "headline": f"{title} is {direction} over {RANGE_LABELS.get(normalized_range, normalized_range.upper())} with {_risk_label(range_percent)} local risk.",
        "sections": sections,
        "metrics": {
            "latest_price_usd": round(latest_price, 8),
            "price_change_usd": round(price_change, 8),
            "price_change_percent": round(change_percent, 6),
            "range_percent": round(range_percent, 6),
            "point_count": len(points),
            "risk_level": _risk_label(range_percent),
        },
    }


def _normalized_point(point: dict[str, Any]) -> dict[str, Any]:
    return {
        "fetched_at": point.get("fetched_at") or point.get("timestamp"),
        "price_usd": float(point["price_usd"]),
    }


def _empty_metrics() -> dict[str, Any]:
    return {
        "latest_price_usd": None,
        "price_change_usd": None,
        "price_change_percent": None,
        "range_percent": None,
        "point_count": 0,
        "risk_level": "unknown",
    }


def _price_section(title: str, latest_price: float, change_percent: float, range_name: str, point_count: int) -> str:
    return (
        f"{title} last traded at {_format_usd(latest_price)}, "
        f"{_direction_phrase(change_percent)} {_format_percent(change_percent, signed=True)} over {RANGE_LABELS.get(range_name, range_name.upper())} "
        f"from {point_count} local points."
    )


def _trend_section(first_price: float, latest_price: float, change_percent: float, point_count: int) -> str:
    if point_count < 2:
        return "Trend is waiting for one more local price point."
    if change_percent >= 2:
        tone = "positive"
        verb = "rose"
    elif change_percent <= -2:
        tone = "negative"
        verb = "fell"
    else:
        tone = "steady"
        verb = "moved"
    return f"Trend is {tone}; local prices {verb} from {_format_usd(first_price)} to {_format_usd(latest_price)}."


def _risk_section(first_price: float, min_price: float, max_price: float, range_percent: float) -> str:
    label = _risk_label(range_percent)
    return (
        f"Risk is {label} because the selected range spans {_format_percent(range_percent)} "
        f"between {_format_usd(min_price)} and {_format_usd(max_price)}."
    )


def _alerts_section(alert_events: list[dict[str, Any]]) -> str:
    if not alert_events:
        return "No unacknowledged alert events are stored."
    latest = alert_events[0]
    count = len(alert_events)
    noun = "event is" if count == 1 else "events are"
    return f"{count} unacknowledged alert {noun} stored; latest: {latest.get('message', 'alert triggered')}."


def _model_confidence_section(prediction_metrics: dict[str, Any]) -> str:
    classifier = prediction_metrics.get("models", {}).get("momentum_classifier")
    if not classifier:
        return "Model confidence is waiting for ready classifier predictions."
    confidence = classifier.get("average_confidence")
    resolved = int(classifier.get("resolved") or 0)
    accuracy = classifier.get("accuracy")
    if confidence is None:
        return "Model confidence is waiting for classifier confidence data."
    if resolved > 0 and accuracy is not None:
        return (
            f"Classifier confidence averages {_format_percent(float(confidence) * 100)} "
            f"with {_format_percent(float(accuracy) * 100)} accuracy across {resolved} resolved predictions."
        )
    return f"Classifier confidence averages {_format_percent(float(confidence) * 100)}; accuracy is waiting for resolved predictions."


def _direction_phrase(change_percent: float) -> str:
    if change_percent > 0:
        return "up"
    if change_percent < 0:
        return "down"
    return "flat"


def _risk_label(range_percent: float) -> str:
    if range_percent >= 8:
        return "high"
    if range_percent >= 3:
        return "medium"
    return "low"


def _coin_title(coin_id: str) -> str:
    return coin_id.replace("-", " ").title()


def _format_usd(value: float) -> str:
    precision = 2 if abs(value) >= 100 else 6
    return f"${value:,.{precision}f}"


def _format_percent(value: float, signed: bool = False) -> str:
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{value:.2f}%"
