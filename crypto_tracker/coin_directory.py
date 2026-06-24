from __future__ import annotations

import json
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


class CoinDirectoryError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class CoinDirectory:
    def __init__(
        self,
        base_url: str,
        store: Any,
        timeout_seconds: int = 10,
        sync_ttl_seconds: int = 24 * 60 * 60,
        urlopen_func: Callable[..., Any] = urlopen,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.store = store
        self.timeout_seconds = timeout_seconds
        self.sync_ttl_seconds = sync_ttl_seconds
        self.urlopen_func = urlopen_func
        self._last_sync_monotonic = 0.0
        self._last_error: str | None = None

    def search(self, query: str = "", limit: int = 20) -> dict[str, Any]:
        query = query.strip()
        cached = self.store.search_coins(query, limit=limit)
        should_sync = not cached or (time.monotonic() - self._last_sync_monotonic) > self.sync_ttl_seconds

        if should_sync:
            try:
                self.sync()
                cached = self.store.search_coins(query, limit=limit)
            except CoinDirectoryError as exc:
                self._last_error = exc.message

        return {
            "coins": cached,
            "stale": self._last_error is not None,
            "error": self._last_error,
        }

    def sync(self) -> int:
        url = f"{self.base_url}/coins/list"
        try:
            with self.urlopen_func(url, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise CoinDirectoryError(f"CoinGecko returned HTTP {exc.code} while loading coins.") from exc
        except URLError as exc:
            raise CoinDirectoryError(f"CoinGecko coin lookup failed: {exc.reason}") from exc
        except (TimeoutError, OSError) as exc:
            raise CoinDirectoryError(f"CoinGecko coin lookup failed: {exc}") from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise CoinDirectoryError("CoinGecko returned an unreadable coin list.") from exc

        if not isinstance(payload, list):
            raise CoinDirectoryError("CoinGecko returned an unexpected coin-list shape.")

        coins = normalize_coin_list(payload)
        inserted = self.store.upsert_coins(coins, source="coingecko")
        self._last_sync_monotonic = time.monotonic()
        self._last_error = None
        return inserted


def normalize_coin_list(payload: list[Any]) -> list[dict[str, str]]:
    coins: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        coin_id = str(item.get("id", "")).strip().lower()
        name = str(item.get("name", "")).strip()
        symbol = str(item.get("symbol", "")).strip().upper()
        if not coin_id or not name or coin_id in seen_ids:
            continue
        seen_ids.add(coin_id)
        coins.append({"id": coin_id, "name": name, "symbol": symbol})
    return coins
