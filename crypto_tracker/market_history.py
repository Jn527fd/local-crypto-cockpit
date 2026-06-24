from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from crypto_tracker.price_service import PriceServiceError, normalize_coin_id


RANGE_OPTIONS: dict[str, dict[str, int | None]] = {
    "live": {"days": None, "seconds": 60 * 60},
    "1h": {"days": 1, "seconds": 60 * 60},
    "1d": {"days": 1, "seconds": 24 * 60 * 60},
    "7d": {"days": 7, "seconds": 7 * 24 * 60 * 60},
    "30d": {"days": 30, "seconds": 30 * 24 * 60 * 60},
}


class MarketHistoryService:
    def __init__(
        self,
        base_url: str,
        store: Any,
        timeout_seconds: int = 15,
        urlopen_func: Callable[..., Any] = urlopen,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.store = store
        self.timeout_seconds = timeout_seconds
        self.urlopen_func = urlopen_func

    def backfill(self, coin_id: str, days: int) -> dict[str, Any]:
        normalized_coin_id = normalize_coin_id(coin_id)
        if days <= 0:
            raise PriceServiceError("Historical backfill days must be positive.", status_code=400, coin_id=normalized_coin_id)

        query = urlencode({"vs_currency": "usd", "days": days})
        url = f"{self.base_url}/coins/{normalized_coin_id}/market_chart?{query}"
        try:
            with self.urlopen_func(url, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise PriceServiceError(
                f"CoinGecko returned HTTP {exc.code} while loading history.",
                status_code=502,
                coin_id=normalized_coin_id,
            ) from exc
        except URLError as exc:
            raise PriceServiceError(
                f"CoinGecko history request failed: {exc.reason}",
                status_code=502,
                coin_id=normalized_coin_id,
            ) from exc
        except (TimeoutError, OSError) as exc:
            raise PriceServiceError(
                f"CoinGecko history request failed: {exc}",
                status_code=502,
                coin_id=normalized_coin_id,
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise PriceServiceError(
                "CoinGecko returned unreadable history data.",
                status_code=502,
                coin_id=normalized_coin_id,
            ) from exc

        points = normalize_market_chart_payload(normalized_coin_id, payload)
        self.store.save_price_points(points, source=f"historical_{days}d")
        return {"coin": normalized_coin_id, "points": points, "stored_points": len(points)}

    def ensure_backfill_for_range(self, coin_id: str, range_name: str) -> dict[str, Any] | None:
        option = RANGE_OPTIONS.get(range_name)
        if option is None:
            raise PriceServiceError("Unsupported chart range.", status_code=400, coin_id=coin_id)
        days = option["days"]
        if days is None:
            return None
        since = since_for_range(range_name)
        existing_points = self.store.get_price_history(coin_id, since=since)
        if len(existing_points) >= 5:
            return {"coin": coin_id, "points": [], "stored_points": 0, "skipped": True}
        return self.backfill(coin_id, int(days))


def normalize_market_chart_payload(coin_id: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    prices = payload.get("prices") if isinstance(payload, dict) else None
    if not isinstance(prices, list):
        raise PriceServiceError("CoinGecko returned an unexpected history shape.", status_code=502, coin_id=coin_id)

    points: list[dict[str, Any]] = []
    seen_timestamps: set[str] = set()
    for entry in prices:
        if not isinstance(entry, (list, tuple)) or len(entry) < 2:
            continue
        try:
            timestamp_ms = float(entry[0])
            price_usd = float(entry[1])
        except (TypeError, ValueError):
            continue
        if timestamp_ms <= 0 or price_usd <= 0:
            continue
        timestamp = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc).isoformat()
        if timestamp in seen_timestamps:
            continue
        seen_timestamps.add(timestamp)
        points.append(
            {
                "coin": coin_id,
                "timestamp": timestamp,
                "fetched_at": timestamp,
                "price_usd": price_usd,
                "change_24h": None,
            }
        )
    return points


def since_for_range(range_name: str, now: datetime | None = None) -> str | None:
    option = RANGE_OPTIONS.get(range_name)
    if option is None:
        raise PriceServiceError("Unsupported chart range.", status_code=400)
    seconds = option["seconds"]
    if seconds is None:
        return None
    current_time = now or datetime.now(timezone.utc)
    return (current_time - timedelta(seconds=int(seconds))).isoformat()
