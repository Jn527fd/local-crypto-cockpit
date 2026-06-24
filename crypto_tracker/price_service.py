from __future__ import annotations

import json
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


COIN_ID_PATTERN = re.compile(r"^[a-z0-9-]{1,80}$")


class PriceServiceError(Exception):
    def __init__(self, message: str, status_code: int = 502, coin_id: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.coin_id = coin_id


class PriceHistoryCache:
    def __init__(self, max_points: int = 120) -> None:
        self.max_points = max_points
        self._points: dict[str, deque[dict[str, Any]]] = defaultdict(lambda: deque(maxlen=max_points))

    def add(self, point: dict[str, Any]) -> None:
        coin_id = point["coin"]
        self._points[coin_id].append(dict(point))

    def get(self, coin_id: str) -> list[dict[str, Any]]:
        normalized_coin_id = normalize_coin_id(coin_id)
        return list(self._points.get(normalized_coin_id, []))


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def timestamp_to_iso(timestamp: int | float | None) -> str | None:
    if timestamp is None:
        return None
    return datetime.fromtimestamp(float(timestamp), tz=timezone.utc).isoformat()


def normalize_coin_id(coin_id: str | None) -> str:
    normalized_coin_id = (coin_id or "").strip().lower()
    if not COIN_ID_PATTERN.match(normalized_coin_id):
        raise PriceServiceError("Choose a valid CoinGecko coin id.", status_code=400, coin_id=normalized_coin_id)
    return normalized_coin_id


def normalize_price_payload(
    coin_id: str,
    payload: dict[str, Any],
    fetched_at: str | None = None,
) -> dict[str, Any]:
    normalized_coin_id = normalize_coin_id(coin_id)
    coin_payload = payload.get(normalized_coin_id)
    if not isinstance(coin_payload, dict) or "usd" not in coin_payload:
        raise PriceServiceError(
            "CoinGecko did not return a USD price for that coin.",
            status_code=404,
            coin_id=normalized_coin_id,
        )

    try:
        price_usd = float(coin_payload["usd"])
    except (TypeError, ValueError) as exc:
        raise PriceServiceError(
            "CoinGecko returned an invalid USD price.",
            status_code=502,
            coin_id=normalized_coin_id,
        ) from exc

    change_24h = coin_payload.get("usd_24h_change")
    if change_24h is not None:
        try:
            change_24h = float(change_24h)
        except (TypeError, ValueError):
            change_24h = None

    return {
        "coin": normalized_coin_id,
        "price_usd": price_usd,
        "change_24h": change_24h,
        "last_updated_at": timestamp_to_iso(coin_payload.get("last_updated_at")),
        "fetched_at": fetched_at or utc_now_iso(),
    }


class PriceService:
    def __init__(
        self,
        base_url: str,
        cache: PriceHistoryCache | None = None,
        store: Any | None = None,
        timeout_seconds: int = 10,
        cache_ttl_seconds: int = 10,
        retry_attempts: int = 2,
        retry_backoff_seconds: float = 0.25,
        throttle_seconds: int = 5,
        urlopen_func: Callable[..., Any] = urlopen,
        sleep_func: Callable[[float], None] = time.sleep,
        monotonic_func: Callable[[], float] = time.monotonic,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.cache = cache
        self.store = store
        self.timeout_seconds = timeout_seconds
        self.cache_ttl_seconds = max(0, int(cache_ttl_seconds))
        self.retry_attempts = max(1, int(retry_attempts))
        self.retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self.throttle_seconds = max(0, int(throttle_seconds))
        self.urlopen_func = urlopen_func
        self.sleep_func = sleep_func
        self.monotonic_func = monotonic_func
        self._response_cache: dict[str, tuple[float, dict[str, Any]]] = {}

    def fetch_current_price(self, coin_id: str) -> dict[str, Any]:
        normalized_coin_id = normalize_coin_id(coin_id)
        cached = self._cached_point(normalized_coin_id)
        if cached and self._cache_age_seconds(normalized_coin_id) <= self.cache_ttl_seconds:
            return self._with_response_status(cached, cache_hit=True)
        if cached and self._cache_age_seconds(normalized_coin_id) <= self.throttle_seconds:
            return self._with_response_status(cached, cache_hit=True, throttled=True)

        query = urlencode(
            {
                "ids": normalized_coin_id,
                "vs_currencies": "usd",
                "include_24hr_change": "true",
                "include_last_updated_at": "true",
            }
        )
        url = f"{self.base_url}/simple/price?{query}"

        try:
            payload = self._fetch_json_with_retry(url)
        except HTTPError as exc:
            return self._stale_or_raise(normalized_coin_id, f"CoinGecko returned HTTP {exc.code}.", exc)
        except URLError as exc:
            return self._stale_or_raise(normalized_coin_id, f"CoinGecko request failed: {exc.reason}", exc)
        except (TimeoutError, OSError) as exc:
            return self._stale_or_raise(normalized_coin_id, f"CoinGecko request failed: {exc}", exc)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            return self._stale_or_raise(normalized_coin_id, "CoinGecko returned an unreadable response.", exc)

        point = normalize_price_payload(normalized_coin_id, payload)
        self._response_cache[normalized_coin_id] = (self.monotonic_func(), dict(point))
        if self.cache is not None:
            self.cache.add(point)
        if self.store is not None:
            self.store.save_price_point(point, source="live")
        return self._with_response_status(point)

    def get_history(self, coin_id: str) -> tuple[str, list[dict[str, Any]]]:
        normalized_coin_id = normalize_coin_id(coin_id)
        if self.store is not None:
            return normalized_coin_id, self.store.get_price_history(normalized_coin_id)
        if self.cache is None:
            return normalized_coin_id, []
        return normalized_coin_id, self.cache.get(normalized_coin_id)

    def _fetch_json_with_retry(self, url: str) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(self.retry_attempts):
            try:
                with self.urlopen_func(url, timeout=self.timeout_seconds) as response:
                    return json.loads(response.read().decode("utf-8"))
            except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                last_error = exc
                if attempt < self.retry_attempts - 1 and self.retry_backoff_seconds > 0:
                    self.sleep_func(self.retry_backoff_seconds * (attempt + 1))
        if last_error is None:
            raise PriceServiceError("CoinGecko request failed.", status_code=502)
        raise last_error

    def _cached_point(self, coin_id: str) -> dict[str, Any] | None:
        cached = self._response_cache.get(coin_id)
        if cached:
            return dict(cached[1])
        if self.store is not None:
            stored = self.store.latest_price(coin_id)
            if stored:
                return dict(stored)
        return None

    def _cache_age_seconds(self, coin_id: str) -> float:
        cached = self._response_cache.get(coin_id)
        if cached is None:
            return float("inf")
        return self.monotonic_func() - cached[0]

    def _stale_or_raise(self, coin_id: str, message: str, exc: Exception) -> dict[str, Any]:
        cached = self._cached_point(coin_id)
        if cached:
            return self._with_response_status(cached, cache_hit=True, stale=True, error=message)
        raise PriceServiceError(message, status_code=502, coin_id=coin_id) from exc

    def _with_response_status(
        self,
        point: dict[str, Any],
        cache_hit: bool = False,
        stale: bool = False,
        throttled: bool = False,
        error: str | None = None,
    ) -> dict[str, Any]:
        return {
            **point,
            "cache_hit": cache_hit,
            "stale": stale,
            "throttled": throttled,
            "source_error": error,
        }
