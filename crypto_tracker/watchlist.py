from __future__ import annotations

from typing import Any


def format_watchlist_price(
    item: dict[str, Any],
    price_point: dict[str, Any] | None = None,
    prediction: dict[str, Any] | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    row_error = error
    if price_point and price_point.get("stale") and price_point.get("source_error"):
        row_error = str(price_point["source_error"])

    formatted = {
        "id": item["id"],
        "name": item.get("name") or item["id"],
        "symbol": item.get("symbol") or "",
        "added_at": item.get("added_at"),
        "ok": row_error is None,
        "error": row_error,
        "price_usd": None,
        "change_24h": None,
        "fetched_at": None,
        "last_updated_at": None,
        "stale": False,
        "prediction": {
            "status": "waiting",
            "direction": None,
            "confidence": None,
        },
    }

    if price_point:
        formatted.update(
            {
                "price_usd": price_point.get("price_usd"),
                "change_24h": price_point.get("change_24h"),
                "fetched_at": price_point.get("fetched_at"),
                "last_updated_at": price_point.get("last_updated_at"),
                "stale": row_error is not None,
            }
        )

    if prediction and prediction.get("status") == "ready":
        formatted["prediction"] = {
            "status": "ready",
            "direction": prediction.get("direction"),
            "confidence": prediction.get("confidence"),
        }

    return formatted
