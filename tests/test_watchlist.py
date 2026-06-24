from __future__ import annotations

import unittest

from crypto_tracker.watchlist import format_watchlist_price


class WatchlistTests(unittest.TestCase):
    def test_watchlist_price_format_includes_prediction_summary(self) -> None:
        item = {"id": "bitcoin", "name": "Bitcoin", "symbol": "BTC", "added_at": "2026-06-22T12:00:00+00:00"}
        price = {
            "price_usd": 100.0,
            "change_24h": 1.25,
            "fetched_at": "2026-06-22T12:01:00+00:00",
            "last_updated_at": "2026-06-22T12:01:00+00:00",
        }
        prediction = {"status": "ready", "direction": "up", "confidence": 0.7}

        formatted = format_watchlist_price(item, price, prediction)

        self.assertTrue(formatted["ok"])
        self.assertEqual(formatted["price_usd"], 100.0)
        self.assertEqual(formatted["prediction"]["direction"], "up")
        self.assertEqual(formatted["prediction"]["confidence"], 0.7)

    def test_watchlist_price_format_marks_stale_errors(self) -> None:
        item = {"id": "ethereum", "name": "Ethereum", "symbol": "ETH"}
        stale_price = {"price_usd": 200.0, "fetched_at": "2026-06-22T12:00:00+00:00"}

        formatted = format_watchlist_price(item, stale_price, error="CoinGecko unavailable")

        self.assertFalse(formatted["ok"])
        self.assertTrue(formatted["stale"])
        self.assertEqual(formatted["error"], "CoinGecko unavailable")
        self.assertEqual(formatted["price_usd"], 200.0)

    def test_watchlist_price_format_uses_price_point_stale_error(self) -> None:
        item = {"id": "bitcoin", "name": "Bitcoin", "symbol": "BTC"}
        stale_price = {
            "price_usd": 100.0,
            "fetched_at": "2026-06-22T12:00:00+00:00",
            "stale": True,
            "source_error": "offline",
        }

        formatted = format_watchlist_price(item, stale_price)

        self.assertFalse(formatted["ok"])
        self.assertTrue(formatted["stale"])
        self.assertEqual(formatted["error"], "offline")


if __name__ == "__main__":
    unittest.main()
