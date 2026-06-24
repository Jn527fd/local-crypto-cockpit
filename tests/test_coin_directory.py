from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import URLError

from crypto_tracker.coin_directory import CoinDirectory, normalize_coin_list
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


class CoinDirectoryTests(unittest.TestCase):
    def make_store(self) -> tuple[tempfile.TemporaryDirectory[str], CryptoTrackerStore]:
        temp_dir = tempfile.TemporaryDirectory()
        store = CryptoTrackerStore(Path(temp_dir.name) / "crypto_tracker.db")
        return temp_dir, store

    def test_normalize_coin_list_skips_invalid_and_duplicate_rows(self) -> None:
        coins = normalize_coin_list(
            [
                {"id": "bitcoin", "symbol": "btc", "name": "Bitcoin"},
                {"id": "bitcoin", "symbol": "xbt", "name": "Bitcoin Duplicate"},
                {"id": "", "symbol": "bad", "name": "Bad"},
                "not-a-dict",
            ]
        )

        self.assertEqual(coins, [{"id": "bitcoin", "name": "Bitcoin", "symbol": "BTC"}])

    def test_search_syncs_and_returns_canonical_ids(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        def fake_urlopen(url: str, timeout: int) -> FakeResponse:
            self.assertTrue(url.endswith("/coins/list"))
            return FakeResponse(
                [
                    {"id": "bitcoin", "symbol": "btc", "name": "Bitcoin"},
                    {"id": "ethereum", "symbol": "eth", "name": "Ethereum"},
                ]
            )

        directory = CoinDirectory("https://example.test", store, urlopen_func=fake_urlopen)
        result = directory.search("bit")

        self.assertFalse(result["stale"])
        self.assertEqual(result["coins"][0]["id"], "bitcoin")
        self.assertEqual(result["coins"][0]["symbol"], "BTC")

    def test_search_returns_cached_rows_when_sync_fails(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)
        store.upsert_coin("bitcoin", symbol="BTC", name="Bitcoin", source="seed")

        def failing_urlopen(url: str, timeout: int) -> FakeResponse:
            raise URLError("offline")

        directory = CoinDirectory("https://example.test", store, sync_ttl_seconds=0, urlopen_func=failing_urlopen)
        result = directory.search("bitcoin")

        self.assertTrue(result["stale"])
        self.assertEqual(result["coins"][0]["id"], "bitcoin")
        self.assertIn("offline", result["error"])


if __name__ == "__main__":
    unittest.main()
