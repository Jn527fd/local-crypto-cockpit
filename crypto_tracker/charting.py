from __future__ import annotations

from typing import Any

from crypto_tracker.price_service import normalize_coin_id


MAX_COMPARISONS = 3


def parse_comparison_coins(raw_value: str | None, base_coin_id: str) -> list[str]:
    base_coin = normalize_coin_id(base_coin_id)
    comparisons: list[str] = []
    for item in (raw_value or "").split(","):
        if not item.strip():
            continue
        coin_id = normalize_coin_id(item)
        if coin_id == base_coin or coin_id in comparisons:
            continue
        comparisons.append(coin_id)
        if len(comparisons) >= MAX_COMPARISONS:
            break
    return comparisons


def build_chart_payload(
    coin_id: str,
    range_name: str,
    prices: list[dict[str, Any]],
    overlays: list[dict[str, Any]] | None = None,
    comparisons: dict[str, list[dict[str, Any]]] | None = None,
    stale: bool = False,
    error: str | None = None,
) -> dict[str, Any]:
    normalized_coin_id = normalize_coin_id(coin_id)
    series = [_chart_point(point) for point in prices]
    summary = _summary(series)
    return {
        "ok": True,
        "coin": normalized_coin_id,
        "range": range_name,
        "series": series,
        "prices": series,
        "summary": summary,
        "volume": {
            "available": False,
            "unit": None,
            "points": [],
            "message": "Volume is not available from the current local price source.",
        },
        "overlays": _normalize_overlays(overlays or []),
        "comparisons": _comparison_payload(comparisons or {}),
        "stale": stale,
        "error": error,
    }


def alert_event_overlays(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    overlays = []
    for event in events:
        overlays.append(
            {
                "type": "alert",
                "label": event.get("rule_type", "alert").replace("_", " "),
                "timestamp": event.get("created_at"),
                "price_usd": event.get("price_usd"),
                "detail": event.get("message", "Alert triggered"),
            }
        )
    return overlays


def prediction_overlays(predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    overlays = []
    for prediction in predictions:
        point_id = prediction.get("point_id")
        if not point_id:
            continue
        label = "Prediction"
        if prediction.get("direction"):
            label = f"Prediction {str(prediction['direction']).upper()}"
        overlays.append(
            {
                "type": "prediction",
                "label": label,
                "timestamp": point_id,
                "price_usd": prediction.get("input_price_usd"),
                "detail": prediction.get("model", "model"),
            }
        )
    return overlays


def _chart_point(point: dict[str, Any]) -> dict[str, Any]:
    return {
        "coin": point["coin"],
        "fetched_at": point["fetched_at"],
        "price_usd": float(point["price_usd"]),
        "change_24h": point.get("change_24h"),
        "source": point.get("source"),
        "volume": None,
    }


def _summary(series: list[dict[str, Any]]) -> dict[str, Any]:
    if not series:
        return {
            "point_count": 0,
            "min_price_usd": None,
            "max_price_usd": None,
            "first_price_usd": None,
            "last_price_usd": None,
            "price_change_usd": None,
            "price_change_percent": None,
        }
    prices = [float(point["price_usd"]) for point in series]
    first_price = prices[0]
    last_price = prices[-1]
    price_change = last_price - first_price
    return {
        "point_count": len(series),
        "min_price_usd": min(prices),
        "max_price_usd": max(prices),
        "first_price_usd": first_price,
        "last_price_usd": last_price,
        "price_change_usd": round(price_change, 8),
        "price_change_percent": round((price_change / first_price) * 100, 6) if first_price > 0 else None,
    }


def _comparison_payload(comparisons: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    rows = []
    for coin_id, points in comparisons.items():
        series = [_comparison_point(point, points) for point in points]
        rows.append(
            {
                "coin": coin_id,
                "series": series,
                "summary": _summary([_chart_point(point) for point in points]),
            }
        )
    return rows


def _comparison_point(point: dict[str, Any], points: list[dict[str, Any]]) -> dict[str, Any]:
    first_price = float(points[0]["price_usd"]) if points else 0.0
    price = float(point["price_usd"])
    return {
        "coin": point["coin"],
        "fetched_at": point["fetched_at"],
        "price_usd": price,
        "change_percent": round(((price - first_price) / first_price) * 100, 6) if first_price > 0 else None,
    }


def _normalize_overlays(overlays: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for overlay in overlays[:24]:
        timestamp = overlay.get("timestamp")
        if not timestamp:
            continue
        normalized.append(
            {
                "type": str(overlay.get("type") or "event"),
                "label": str(overlay.get("label") or "Event"),
                "timestamp": str(timestamp),
                "price_usd": _optional_float(overlay.get("price_usd")),
                "detail": str(overlay.get("detail") or ""),
            }
        )
    return normalized


def _optional_float(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None
