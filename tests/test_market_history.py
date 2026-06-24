from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from crypto_tracker.market_history import MarketHistoryService, normalize_market_chart_payload, since_for_range
from crypto_tracker.storage import CryptoTrackerStore


class FakeResponse:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class MarketHistoryTests(unittest.TestCase):
    def make_store(self) -> tuple[tempfile.TemporaryDirectory[str], CryptoTrackerStore]:
        temp_dir = tempfile.TemporaryDirectory()
        store = CryptoTrackerStore(Path(temp_dir.name) / "crypto_tracker.db")
        return temp_dir, store

    def test_normalize_market_chart_payload_skips_invalid_and_duplicate_points(self) -> None:
        points = normalize_market_chart_payload(
            "bitcoin",
            {
                "prices": [
                    [1710000000000, 50000],
                    [1710000000000, 50100],
                    ["bad", 1],
                    [1710003600000, -1],
                    [1710007200000, 50200],
                ]
            },
        )

        self.assertEqual(len(points), 2)
        self.assertEqual(points[0]["price_usd"], 50000)
        self.assertEqual(points[1]["price_usd"], 50200)

    def test_backfill_is_idempotent(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        def fake_urlopen(url: str, timeout: int) -> FakeResponse:
            self.assertIn("/coins/bitcoin/market_chart", url)
            return FakeResponse({"prices": [[1710000000000, 50000], [1710003600000, 50100]]})

        history = MarketHistoryService("https://example.test", store, urlopen_func=fake_urlopen)
        history.backfill("bitcoin", days=1)
        history.backfill("bitcoin", days=1)

        points = store.get_price_history("bitcoin")

        self.assertEqual(len(points), 2)

    def test_backfill_skips_when_range_has_enough_points(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)
        for index in range(5):
            store.save_price_point(
                {
                    "coin": "bitcoin",
                    "price_usd": 50000 + index,
                    "fetched_at": f"2026-06-22T12:0{index}:00+00:00",
                },
                source="historical",
            )

        def failing_urlopen(url: str, timeout: int) -> FakeResponse:
            raise AssertionError("Backfill should not call CoinGecko when enough points are stored")

        history = MarketHistoryService("https://example.test", store, urlopen_func=failing_urlopen)
        result = history.ensure_backfill_for_range("bitcoin", "30d")

        self.assertTrue(result["skipped"])

    def test_since_for_range_returns_expected_window(self) -> None:
        now = datetime(2026, 6, 22, 12, tzinfo=timezone.utc)

        self.assertEqual(since_for_range("1h", now), "2026-06-22T11:00:00+00:00")
        self.assertEqual(since_for_range("1d", now), "2026-06-21T12:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
