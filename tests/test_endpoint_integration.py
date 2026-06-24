from __future__ import annotations

import tempfile
import unittest
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

try:
    from app import DEFAULT_COINS, CryptoTrackerDependencies, create_app

    HAS_FLASK = True
except ModuleNotFoundError as exc:
    if exc.name != "flask":
        raise
    DEFAULT_COINS = []
    CryptoTrackerDependencies = None
    create_app = None
    HAS_FLASK = False

from crypto_tracker.accuracy import AccuracyTracker
from crypto_tracker.game import TradingGame
from crypto_tracker.price_service import PriceHistoryCache, PriceServiceError, normalize_coin_id
from crypto_tracker.storage import CryptoTrackerStore


PUBLIC_METHODS = {"GET", "POST", "DELETE"}


@dataclass
class EndpointFixture:
    app: Any
    client: Any
    dependencies: Any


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
                    "change_24h": 0.5,
                }
            )
        self.store.save_price_points(points, source="fixture")

    def fetch_current_price(self, coin_id: str) -> dict[str, Any]:
        normalized_coin_id, history = self.get_history(coin_id)
        if not history:
            raise PriceServiceError(
                "No fixture price is available.",
                status_code=404,
                coin_id=normalized_coin_id,
            )
        latest = dict(history[-1])
        latest["timestamp"] = latest["fetched_at"]
        return latest

    def get_history(self, coin_id: str) -> tuple[str, list[dict[str, Any]]]:
        normalized_coin_id = normalize_coin_id(coin_id)
        return normalized_coin_id, self.store.get_price_history(normalized_coin_id)


def _setup_watchlist(fixture: EndpointFixture) -> None:
    fixture.dependencies.store.add_watchlist_coin("bitcoin")


def _setup_portfolio_holding(fixture: EndpointFixture) -> None:
    fixture.dependencies.store.set_portfolio_holding(1, "bitcoin", quantity=2, average_cost_usd=90)


def _alert_rule_path(fixture: EndpointFixture) -> str:
    rule_id = fixture.dependencies.store.create_alert_rule("bitcoin", "above", 100.0)
    return f"/api/alerts/{rule_id}"


def _setup_started_game(fixture: EndpointFixture) -> None:
    response = fixture.client.post(
        "/api/game/start",
        json={
            "coin": "bitcoin",
            "starting_cash": 1000,
            "starting_coins": 1,
            "strategy": "hold",
        },
    )
    if response.status_code != 200:
        raise AssertionError(response.get_data(as_text=True))


def _route_id(method: str, rule: str) -> str:
    return f"{method} {rule}"


SUCCESS_CASES = [
    {"route": "GET /", "method": "GET", "path": "/", "expect_json_ok": False, "contains": "Crypto Tracker"},
    {"route": "GET /health", "method": "GET", "path": "/health"},
    {"route": "GET /api/coins", "method": "GET", "path": "/api/coins?q=bit&limit=5"},
    {"route": "GET /api/strategies", "method": "GET", "path": "/api/strategies"},
    {"route": "GET /api/profiles", "method": "GET", "path": "/api/profiles"},
    {"route": "POST /api/profiles", "method": "POST", "path": "/api/profiles", "json": {"display_name": "Ada"}},
    {
        "route": "POST /api/profiles/<int:profile_id>/settings",
        "method": "POST",
        "path": "/api/profiles/1/settings",
        "json": {"settings": {"refresh_seconds": "10"}},
    },
    {
        "route": "GET /api/portfolio",
        "method": "GET",
        "path": "/api/portfolio?profile_id=1",
        "setup": _setup_portfolio_holding,
    },
    {
        "route": "POST /api/portfolio/holdings",
        "method": "POST",
        "path": "/api/portfolio/holdings",
        "json": {"profile_id": 1, "coin": "bitcoin", "quantity": 2, "average_cost_usd": 90},
    },
    {
        "route": "GET /api/export/<dataset>",
        "method": "GET",
        "path": "/api/export/prices?coin=bitcoin",
        "expect_json_ok": False,
        "mimetype": "text/csv",
        "contains": "price_usd",
    },
    {
        "route": "GET /api/report",
        "method": "GET",
        "path": "/api/report?coin=bitcoin",
        "expect_json_ok": False,
        "mimetype": "text/markdown",
        "contains": "# Crypto Tracker Report: bitcoin",
    },
    {"route": "GET /api/watchlist", "method": "GET", "path": "/api/watchlist"},
    {
        "route": "POST /api/watchlist",
        "method": "POST",
        "path": "/api/watchlist",
        "json": {"coin": "bitcoin"},
    },
    {
        "route": "DELETE /api/watchlist/<coin_id>",
        "method": "DELETE",
        "path": "/api/watchlist/bitcoin",
        "setup": _setup_watchlist,
    },
    {
        "route": "GET /api/watchlist/prices",
        "method": "GET",
        "path": "/api/watchlist/prices",
        "setup": _setup_watchlist,
    },
    {"route": "GET /api/alerts", "method": "GET", "path": "/api/alerts?coin=bitcoin"},
    {
        "route": "POST /api/alerts",
        "method": "POST",
        "path": "/api/alerts",
        "json": {"coin": "bitcoin", "type": "above", "threshold": 100},
    },
    {"route": "DELETE /api/alerts/<int:rule_id>", "method": "DELETE", "path": _alert_rule_path},
    {
        "route": "POST /api/alerts/events/clear",
        "method": "POST",
        "path": "/api/alerts/events/clear",
        "json": {"coin": "bitcoin"},
    },
    {"route": "GET /api/price", "method": "GET", "path": "/api/price?coin=bitcoin"},
    {"route": "GET /api/history", "method": "GET", "path": "/api/history?coin=bitcoin&range=1d"},
    {"route": "GET /api/chart", "method": "GET", "path": "/api/chart?coin=bitcoin&range=1d&compare=ethereum"},
    {"route": "GET /api/briefing", "method": "GET", "path": "/api/briefing?coin=bitcoin&range=1h"},
    {"route": "GET /api/prediction", "method": "GET", "path": "/api/prediction?coin=bitcoin"},
    {"route": "GET /api/model-metrics", "method": "GET", "path": "/api/model-metrics?coin=bitcoin"},
    {
        "route": "POST /api/lstm/train",
        "method": "POST",
        "path": "/api/lstm/train",
        "json": {"coin": "bitcoin", "epochs": 1, "lookback": 3},
        "patch_train": True,
    },
    {
        "route": "POST /api/backtest",
        "method": "POST",
        "path": "/api/backtest",
        "json": {"coin": "bitcoin", "lookback": 3, "strategy": "momentum"},
    },
    {
        "route": "POST /api/guess",
        "method": "POST",
        "path": "/api/guess",
        "json": {"coin": "bitcoin", "direction": "up"},
    },
    {"route": "GET /api/accuracy", "method": "GET", "path": "/api/accuracy?coin=bitcoin"},
    {"route": "GET /api/game", "method": "GET", "path": "/api/game?coin=bitcoin"},
    {
        "route": "POST /api/game/start",
        "method": "POST",
        "path": "/api/game/start",
        "json": {"coin": "bitcoin", "starting_cash": 1000, "starting_coins": 1, "strategy": "hold"},
    },
    {"route": "POST /api/game/stop", "method": "POST", "path": "/api/game/stop"},
    {
        "route": "POST /api/game/buy",
        "method": "POST",
        "path": "/api/game/buy",
        "json": {"amount_usd": 100},
        "setup": _setup_started_game,
    },
    {
        "route": "POST /api/game/sell",
        "method": "POST",
        "path": "/api/game/sell",
        "json": {"coin_amount": 0.1},
        "setup": _setup_started_game,
    },
]


FAILURE_CASES = [
    {"route": "GET /", "method": "POST", "path": "/", "status": 405},
    {"route": "GET /health", "method": "POST", "path": "/health", "status": 405},
    {"route": "GET /api/coins", "method": "POST", "path": "/api/coins", "status": 405},
    {"route": "GET /api/strategies", "method": "POST", "path": "/api/strategies", "status": 405},
    {"route": "GET /api/profiles", "method": "PUT", "path": "/api/profiles", "status": 405},
    {"route": "POST /api/profiles", "method": "POST", "path": "/api/profiles", "json": {"display_name": ""}},
    {
        "route": "POST /api/profiles/<int:profile_id>/settings",
        "method": "POST",
        "path": "/api/profiles/1/settings",
        "json": {"settings": []},
    },
    {"route": "GET /api/portfolio", "method": "POST", "path": "/api/portfolio", "status": 405},
    {
        "route": "POST /api/portfolio/holdings",
        "method": "POST",
        "path": "/api/portfolio/holdings",
        "json": {"profile_id": 1, "coin": "bitcoin", "quantity": -1, "average_cost_usd": 90},
    },
    {"route": "GET /api/export/<dataset>", "method": "GET", "path": "/api/export/unknown"},
    {"route": "GET /api/report", "method": "POST", "path": "/api/report", "status": 405},
    {"route": "GET /api/watchlist", "method": "DELETE", "path": "/api/watchlist", "status": 405},
    {"route": "POST /api/watchlist", "method": "POST", "path": "/api/watchlist", "json": {"coin": ""}},
    {
        "route": "DELETE /api/watchlist/<coin_id>",
        "method": "POST",
        "path": "/api/watchlist/bitcoin",
        "status": 405,
    },
    {"route": "GET /api/watchlist/prices", "method": "POST", "path": "/api/watchlist/prices", "status": 405},
    {"route": "GET /api/alerts", "method": "PUT", "path": "/api/alerts", "status": 405},
    {"route": "POST /api/alerts", "method": "POST", "path": "/api/alerts", "json": {"type": "unknown"}},
    {"route": "DELETE /api/alerts/<int:rule_id>", "method": "POST", "path": "/api/alerts/1", "status": 405},
    {"route": "POST /api/alerts/events/clear", "method": "GET", "path": "/api/alerts/events/clear", "status": 405},
    {"route": "GET /api/price", "method": "GET", "path": "/api/price?coin=bad$"},
    {"route": "GET /api/history", "method": "GET", "path": "/api/history?coin=bitcoin&range=nope"},
    {"route": "GET /api/chart", "method": "GET", "path": "/api/chart?coin=bitcoin&range=nope"},
    {"route": "GET /api/briefing", "method": "GET", "path": "/api/briefing?coin=bitcoin&range=nope"},
    {"route": "GET /api/prediction", "method": "GET", "path": "/api/prediction?coin=bad$"},
    {"route": "GET /api/model-metrics", "method": "GET", "path": "/api/model-metrics?coin=bitcoin&range=nope"},
    {
        "route": "POST /api/lstm/train",
        "method": "POST",
        "path": "/api/lstm/train",
        "json": {"coin": "bitcoin", "lookback": "bad"},
    },
    {"route": "POST /api/backtest", "method": "POST", "path": "/api/backtest", "json": {"strategy": "unknown"}},
    {"route": "POST /api/guess", "method": "POST", "path": "/api/guess", "json": {"direction": "sideways"}},
    {"route": "GET /api/accuracy", "method": "GET", "path": "/api/accuracy?coin=bad$"},
    {"route": "GET /api/game", "method": "POST", "path": "/api/game", "status": 405},
    {
        "route": "POST /api/game/start",
        "method": "POST",
        "path": "/api/game/start",
        "json": {"coin": "bitcoin", "strategy": "unknown"},
    },
    {"route": "POST /api/game/stop", "method": "GET", "path": "/api/game/stop", "status": 405},
    {"route": "POST /api/game/buy", "method": "POST", "path": "/api/game/buy", "json": {"amount_usd": 100}},
    {
        "route": "POST /api/game/sell",
        "method": "POST",
        "path": "/api/game/sell",
        "json": {"coin_amount": 0.1},
    },
]


@unittest.skipUnless(HAS_FLASK, "Flask is not installed in this Python environment")
class EndpointIntegrationTests(unittest.TestCase):
    def test_success_and_failure_matrices_cover_every_public_route(self) -> None:
        with self.client_fixture() as fixture:
            expected_routes = self.public_route_ids(fixture.app)

        self.assertEqual(expected_routes, {case["route"] for case in SUCCESS_CASES})
        self.assertEqual(expected_routes, {case["route"] for case in FAILURE_CASES})

    def test_every_public_route_has_success_case(self) -> None:
        with self.client_fixture() as fixture:
            for case in SUCCESS_CASES:
                with self.subTest(route=case["route"]):
                    self.run_setup(case, fixture)
                    response = self.run_case(case, fixture)

                    self.assertEqual(response.status_code, case.get("status", 200))
                    self.assert_expected_body(case, response)

    def test_every_public_route_has_failure_case(self) -> None:
        with self.client_fixture() as fixture:
            for case in FAILURE_CASES:
                with self.subTest(route=case["route"]):
                    self.run_setup(case, fixture)
                    response = self.run_case(case, fixture)

                    self.assertEqual(response.status_code, case.get("status", 400))
                    if response.is_json:
                        body = response.get_json()
                        self.assertFalse(body["ok"])
                        self.assertIn("error", body)

    @contextmanager
    def client_fixture(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "endpoint-tests.db"
            model_dir = Path(temp_dir) / "models"
            store = CryptoTrackerStore(db_path)
            default_coins = [dict(coin) for coin in DEFAULT_COINS]
            store.upsert_coins(default_coins, source="seed")

            price_service = FakePriceService(store)
            price_service.seed("bitcoin", [100 + index for index in range(30)])
            price_service.seed("ethereum", [200 + index for index in range(30)])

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
                {"TESTING": True, "DATABASE_PATH": str(db_path), "MODEL_DIR": str(model_dir)},
                dependencies=dependencies,
            )
            yield EndpointFixture(app=flask_app, client=flask_app.test_client(), dependencies=dependencies)

    def run_case(self, case: dict[str, Any], fixture: EndpointFixture):
        path = self.resolve_path(case["path"], fixture)
        request_kwargs = {}
        if "json" in case:
            request_kwargs["json"] = case["json"]

        if case.get("patch_train"):
            result = {"ok": True, "status": "trained", "training_points": 30}
            with patch("app.train_lstm_model", return_value=result):
                return fixture.client.open(path, method=case["method"], **request_kwargs)
        return fixture.client.open(path, method=case["method"], **request_kwargs)

    def run_setup(self, case: dict[str, Any], fixture: EndpointFixture) -> None:
        setup = case.get("setup")
        if setup is not None:
            setup(fixture)

    def resolve_path(self, path: str | Any, fixture: EndpointFixture) -> str:
        return path(fixture) if callable(path) else path

    def assert_expected_body(self, case: dict[str, Any], response: Any) -> None:
        if case.get("mimetype"):
            self.assertEqual(response.mimetype, case["mimetype"])
        if case.get("expect_json_ok", True):
            body = response.get_json()
            self.assertTrue(body["ok"])
        if case.get("contains"):
            self.assertIn(case["contains"], response.get_data(as_text=True))

    def public_route_ids(self, flask_app: Any) -> set[str]:
        route_ids = set()
        for rule in flask_app.url_map.iter_rules():
            if rule.endpoint == "static":
                continue
            for method in sorted(rule.methods & PUBLIC_METHODS):
                route_ids.add(_route_id(method, rule.rule))
        return route_ids


if __name__ == "__main__":
    unittest.main()
