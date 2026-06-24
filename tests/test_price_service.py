from __future__ import annotations

import json
import unittest
from urllib.error import URLError

from crypto_tracker.price_service import (
    PriceHistoryCache,
    PriceService,
    PriceServiceError,
    normalize_coin_id,
    normalize_price_payload,
)


class FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class PriceServiceTests(unittest.TestCase):
    def test_normalize_coin_id_accepts_coingecko_ids(self) -> None:
        self.assertEqual(normalize_coin_id(" Bitcoin "), "bitcoin")
        self.assertEqual(normalize_coin_id("bitcoin-cash"), "bitcoin-cash")

    def test_normalize_coin_id_rejects_invalid_input(self) -> None:
        with self.assertRaises(PriceServiceError) as context:
            normalize_coin_id("../bitcoin")

        self.assertEqual(context.exception.status_code, 400)

    def test_normalize_price_payload_formats_expected_fields(self) -> None:
        point = normalize_price_payload(
            "bitcoin",
            {
                "bitcoin": {
                    "usd": "62500.25",
                    "usd_24h_change": "1.75",
                    "last_updated_at": 1710000000,
                }
            },
            fetched_at="2026-06-22T20:00:00+00:00",
        )

        self.assertEqual(point["coin"], "bitcoin")
        self.assertEqual(point["price_usd"], 62500.25)
        self.assertEqual(point["change_24h"], 1.75)
        self.assertEqual(point["last_updated_at"], "2024-03-09T16:00:00+00:00")
        self.assertEqual(point["fetched_at"], "2026-06-22T20:00:00+00:00")

    def test_missing_usd_price_becomes_not_found_error(self) -> None:
        with self.assertRaises(PriceServiceError) as context:
            normalize_price_payload("bitcoin", {"ethereum": {"usd": 100}})

        self.assertEqual(context.exception.status_code, 404)

    def test_cache_keeps_recent_points_per_coin(self) -> None:
        cache = PriceHistoryCache(max_points=2)
        cache.add({"coin": "bitcoin", "price_usd": 1, "fetched_at": "a"})
        cache.add({"coin": "bitcoin", "price_usd": 2, "fetched_at": "b"})
        cache.add({"coin": "bitcoin", "price_usd": 3, "fetched_at": "c"})
        cache.add({"coin": "ethereum", "price_usd": 4, "fetched_at": "d"})

        self.assertEqual([point["price_usd"] for point in cache.get("bitcoin")], [2, 3])
        self.assertEqual([point["price_usd"] for point in cache.get("ethereum")], [4])

    def test_get_history_returns_normalized_coin_and_ordered_points(self) -> None:
        cache = PriceHistoryCache(max_points=4)
        cache.add({"coin": "bitcoin", "price_usd": 10, "fetched_at": "a"})
        cache.add({"coin": "bitcoin", "price_usd": 12, "fetched_at": "b"})
        service = PriceService("https://example.test", cache=cache)

        coin_id, history = service.get_history(" Bitcoin ")

        self.assertEqual(coin_id, "bitcoin")
        self.assertEqual([point["price_usd"] for point in history], [10, 12])

    def test_fetch_current_price_uses_injected_fetcher_and_caches_result(self) -> None:
        cache = PriceHistoryCache(max_points=4)

        def fake_urlopen(url: str, timeout: int) -> FakeResponse:
            self.assertIn("ids=bitcoin", url)
            self.assertEqual(timeout, 10)
            return FakeResponse({"bitcoin": {"usd": 65000, "usd_24h_change": -0.25}})

        service = PriceService("https://example.test", cache=cache, urlopen_func=fake_urlopen)
        point = service.fetch_current_price("bitcoin")

        self.assertEqual(point["price_usd"], 65000.0)
        self.assertEqual(point["change_24h"], -0.25)
        self.assertEqual(cache.get("bitcoin")[0]["price_usd"], 65000.0)
        self.assertFalse(point["cache_hit"])
        self.assertFalse(point["stale"])

    def test_fetch_current_price_uses_ttl_cache(self) -> None:
        calls = {"count": 0}

        def fake_urlopen(url: str, timeout: int) -> FakeResponse:
            calls["count"] += 1
            return FakeResponse({"bitcoin": {"usd": 65000 + calls["count"]}})

        service = PriceService(
            "https://example.test",
            cache_ttl_seconds=30,
            throttle_seconds=5,
            urlopen_func=fake_urlopen,
        )

        first = service.fetch_current_price("bitcoin")
        second = service.fetch_current_price("bitcoin")

        self.assertEqual(calls["count"], 1)
        self.assertEqual(first["price_usd"], second["price_usd"])
        self.assertTrue(second["cache_hit"])

    def test_fetch_current_price_retries_transient_errors(self) -> None:
        calls = {"count": 0}
        sleeps: list[float] = []

        def flaky_urlopen(url: str, timeout: int) -> FakeResponse:
            calls["count"] += 1
            if calls["count"] == 1:
                raise URLError("temporary")
            return FakeResponse({"bitcoin": {"usd": 65000}})

        service = PriceService(
            "https://example.test",
            retry_attempts=2,
            retry_backoff_seconds=0.25,
            urlopen_func=flaky_urlopen,
            sleep_func=sleeps.append,
        )

        point = service.fetch_current_price("bitcoin")

        self.assertEqual(point["price_usd"], 65000.0)
        self.assertEqual(calls["count"], 2)
        self.assertEqual(sleeps, [0.25])

    def test_fetch_current_price_returns_stale_cache_after_api_failure(self) -> None:
        now = {"value": 0.0}
        calls = {"count": 0}

        def flaky_urlopen(url: str, timeout: int) -> FakeResponse:
            calls["count"] += 1
            if calls["count"] > 1:
                raise URLError("offline")
            return FakeResponse({"bitcoin": {"usd": 65000}})

        service = PriceService(
            "https://example.test",
            cache_ttl_seconds=1,
            throttle_seconds=1,
            retry_attempts=1,
            urlopen_func=flaky_urlopen,
            monotonic_func=lambda: now["value"],
        )

        service.fetch_current_price("bitcoin")
        now["value"] = 2.0
        stale = service.fetch_current_price("bitcoin")

        self.assertEqual(stale["price_usd"], 65000.0)
        self.assertTrue(stale["stale"])
        self.assertIn("offline", stale["source_error"])

    def test_fetch_current_price_throttles_per_coin(self) -> None:
        now = {"value": 0.0}
        calls = {"count": 0}

        def fake_urlopen(url: str, timeout: int) -> FakeResponse:
            calls["count"] += 1
            return FakeResponse({"bitcoin": {"usd": 65000 + calls["count"]}})

        service = PriceService(
            "https://example.test",
            cache_ttl_seconds=0,
            throttle_seconds=10,
            urlopen_func=fake_urlopen,
            monotonic_func=lambda: now["value"],
        )

        service.fetch_current_price("bitcoin")
        now["value"] = 2.0
        throttled = service.fetch_current_price("bitcoin")

        self.assertEqual(calls["count"], 1)
        self.assertTrue(throttled["throttled"])

    def test_fetch_current_price_wraps_network_errors(self) -> None:
        def failing_urlopen(url: str, timeout: int) -> FakeResponse:
            raise URLError("offline")

        service = PriceService("https://example.test", urlopen_func=failing_urlopen)

        with self.assertRaises(PriceServiceError) as context:
            service.fetch_current_price("bitcoin")

        self.assertEqual(context.exception.status_code, 502)
        self.assertIn("offline", context.exception.message)


if __name__ == "__main__":
    unittest.main()
