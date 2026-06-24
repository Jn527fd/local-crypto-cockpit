from __future__ import annotations

import tempfile
import threading
import unittest
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from app import DEFAULT_COINS, CryptoTrackerDependencies, create_app
    from playwright.sync_api import BrowserContext, Page, sync_playwright
    from werkzeug.serving import make_server

    HAS_BROWSER_DEPS = True
except ModuleNotFoundError as exc:
    if exc.name not in {"flask", "playwright", "werkzeug"}:
        raise
    DEFAULT_COINS = []
    CryptoTrackerDependencies = None
    create_app = None
    sync_playwright = None
    make_server = None
    HAS_BROWSER_DEPS = False

from crypto_tracker.accuracy import AccuracyTracker
from crypto_tracker.game import TradingGame
from crypto_tracker.price_service import PriceHistoryCache, PriceServiceError, normalize_coin_id
from crypto_tracker.storage import CryptoTrackerStore


class FakeCoinDirectory:
    def __init__(self, store: CryptoTrackerStore) -> None:
        self.store = store

    def search(self, query: str = "", limit: int = 20) -> dict[str, Any]:
        return {
            "coins": self.store.search_coins(query, limit=limit),
            "stale": False,
            "error": None,
        }


class FakeMarketHistory:
    def ensure_backfill_for_range(self, coin_id: str, range_name: str) -> dict[str, Any]:
        return {"coin": coin_id, "range": range_name, "stored_points": 0}


class FakePriceService:
    def __init__(self, store: CryptoTrackerStore) -> None:
        self.store = store

    def seed(self, coin_id: str, prices: list[float]) -> None:
        normalized_coin_id = normalize_coin_id(coin_id)
        start = datetime.now(timezone.utc) - timedelta(minutes=len(prices))
        points = []
        for index, price in enumerate(prices):
            timestamp = (start + timedelta(minutes=index)).isoformat()
            points.append(
                {
                    "coin": normalized_coin_id,
                    "timestamp": timestamp,
                    "fetched_at": timestamp,
                    "price_usd": float(price),
                    "change_24h": 1.25,
                }
            )
        self.store.save_price_points(points, source="browser_fixture")

    def fetch_current_price(self, coin_id: str) -> dict[str, Any]:
        normalized_coin_id, history = self.get_history(coin_id)
        if not history:
            raise PriceServiceError("No browser fixture price is available.", status_code=404, coin_id=normalized_coin_id)
        latest = dict(history[-1])
        latest["timestamp"] = latest["fetched_at"]
        return latest

    def get_history(self, coin_id: str) -> tuple[str, list[dict[str, Any]]]:
        normalized_coin_id = normalize_coin_id(coin_id)
        return normalized_coin_id, self.store.get_price_history(normalized_coin_id)


@dataclass
class BrowserAppFixture:
    base_url: str
    temp_dir: tempfile.TemporaryDirectory[str]
    server: Any
    thread: threading.Thread

    def close(self) -> None:
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.temp_dir.cleanup()


def create_browser_fixture() -> BrowserAppFixture:
    temp_dir = tempfile.TemporaryDirectory()
    db_path = Path(temp_dir.name) / "browser-tests.db"
    model_dir = Path(temp_dir.name) / "models"
    store = CryptoTrackerStore(db_path)
    default_coins = [dict(coin) for coin in DEFAULT_COINS]
    store.upsert_coins(default_coins, source="seed")

    price_service = FakePriceService(store)
    price_service.seed("bitcoin", [100 + index for index in range(30)])
    price_service.seed("ethereum", [200 + (index * 1.5) for index in range(30)])

    dependencies = CryptoTrackerDependencies(
        store=store,
        coin_directory=FakeCoinDirectory(store),
        market_history=FakeMarketHistory(),
        price_cache=PriceHistoryCache(max_points=30),
        price_service=price_service,
        accuracy_tracker=AccuracyTracker(max_records=100),
        trading_game=TradingGame(),
        model_dir=str(model_dir),
        default_coins=default_coins,
    )
    flask_app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(db_path),
            "MODEL_DIR": str(model_dir),
            "DEFAULT_REFRESH_SECONDS": 300,
        },
        dependencies=dependencies,
    )
    server = make_server("127.0.0.1", 0, flask_app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return BrowserAppFixture(
        base_url=f"http://127.0.0.1:{server.server_port}",
        temp_dir=temp_dir,
        server=server,
        thread=thread,
    )


@unittest.skipUnless(HAS_BROWSER_DEPS, "Playwright, Flask, or Werkzeug is not installed in this Python environment")
class BrowserUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixture = create_browser_fixture()
        cls.playwright_context = sync_playwright().start()
        cls.browser = cls.playwright_context.chromium.launch()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.playwright_context.stop()
        cls.fixture.close()

    def setUp(self) -> None:
        self.console_errors: list[str] = []
        self.context: BrowserContext = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.page: Page = self.context.new_page()
        self.page.on("console", self.record_console_message)
        self.page.on("pageerror", lambda error: self.console_errors.append(str(error)))

    def tearDown(self) -> None:
        self.context.close()
        self.assertEqual([], self.console_errors)

    def record_console_message(self, message: Any) -> None:
        if message.type == "error":
            self.console_errors.append(message.text)

    def goto_dashboard(self) -> None:
        self.page.goto(self.fixture.base_url, wait_until="networkidle")
        self.page.locator("#currentPrice").wait_for(state="visible")
        self.page.wait_for_function("document.querySelector('#currentPrice').textContent !== '$--'")
        self.page.wait_for_function("document.querySelector('#chartStatus').textContent !== 'Loading'")

    def test_health_endpoint_works_in_browser(self) -> None:
        self.page.goto(f"{self.fixture.base_url}/health", wait_until="networkidle")
        self.assertIn('"healthy"', self.page.locator("body").inner_text())

    def test_dashboard_chart_controls_and_console_are_clean(self) -> None:
        self.goto_dashboard()

        self.assertIn("Crypto Tracker", self.page.title())
        self.assertTrue(self.page.locator("#tab-track").is_visible())
        self.assertTrue(self.page.locator("#priceChart").is_visible())
        self.assertGreater(self.page.locator("#priceChart").bounding_box()["width"], 300)
        self.page.wait_for_function("document.querySelector('#briefingHeadline').textContent.includes('Bitcoin')")
        self.assertIn("local", self.page.locator("#briefingPrice").inner_text())

        range_button = self.page.locator("[data-range='7d']")
        range_button.click()
        self.assertIn("is-active", range_button.get_attribute("class") or "")
        self.page.wait_for_function("document.querySelector('#chartStatus').textContent === '7D'")
        self.page.wait_for_function("document.querySelector('#briefingState').textContent === '7D brief'")

        scrubber = self.page.locator("#chartScrubber")
        self.assertEqual("100", scrubber.input_value())
        self.page.locator("#chartZoomIn").click()
        self.assertEqual("85", scrubber.input_value())
        self.page.locator("#chartZoomOut").click()
        self.assertEqual("100", scrubber.input_value())
        self.page.locator("#chartZoomIn").click()
        self.page.locator("#chartResetZoom").click()
        self.assertEqual("100", scrubber.input_value())

        scrubber.evaluate("(element) => { element.value = '55'; element.dispatchEvent(new Event('input', { bubbles: true })); }")
        self.assertEqual("55", scrubber.input_value())

        with self.page.expect_response(lambda response: "/api/chart" in response.url and "compare=ethereum" in response.url):
            self.page.locator("#chartComparison").select_option("ethereum")

        canvas_box = self.page.locator("#priceChart").bounding_box()
        self.page.mouse.move(canvas_box["x"] + canvas_box["width"] / 2, canvas_box["y"] + canvas_box["height"] / 2)
        self.page.locator("#chartTooltip").wait_for(state="visible")

    def test_mobile_viewport_renders_dashboard_and_chart(self) -> None:
        self.context.close()
        self.context = self.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        self.page = self.context.new_page()
        self.page.on("console", self.record_console_message)
        self.page.on("pageerror", lambda error: self.console_errors.append(str(error)))

        self.goto_dashboard()

        self.assertTrue(self.page.locator(".app-shell").is_visible())
        self.assertTrue(self.page.locator("#priceChart").is_visible())
        self.assertTrue(self.page.locator("#briefingHeadline").is_visible())
        self.assertGreater(self.page.locator("#priceChart").bounding_box()["width"], 250)


if __name__ == "__main__":
    unittest.main()
