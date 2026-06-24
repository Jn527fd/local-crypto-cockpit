from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from crypto_tracker.storage import CryptoTrackerStore


class StorageTests(unittest.TestCase):
    def make_store(self) -> tuple[tempfile.TemporaryDirectory[str], CryptoTrackerStore]:
        temp_dir = tempfile.TemporaryDirectory()
        store = CryptoTrackerStore(Path(temp_dir.name) / "crypto_tracker.db")
        return temp_dir, store

    def test_initializes_schema_from_empty_database(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.upsert_coin("bitcoin", symbol="btc", name="Bitcoin")

        self.assertEqual(store.search_coins("bitcoin")[0]["id"], "bitcoin")
        self.assertEqual(store.list_profiles()[0]["display_name"], "Local User")

    def test_price_points_are_idempotent_by_coin_and_timestamp(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        point = {
            "coin": "bitcoin",
            "price_usd": 100.0,
            "change_24h": 1.2,
            "fetched_at": "2026-06-22T20:00:00+00:00",
        }
        store.save_price_point(point)
        store.save_price_point({**point, "price_usd": 101.0})

        history = store.get_price_history("bitcoin")

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["price_usd"], 101.0)

    def test_price_history_filters_by_since_timestamp(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.save_price_point({"coin": "bitcoin", "price_usd": 100, "fetched_at": "2026-06-22T10:00:00+00:00"})
        store.save_price_point({"coin": "bitcoin", "price_usd": 110, "fetched_at": "2026-06-22T12:00:00+00:00"})

        history = store.get_price_history("bitcoin", since="2026-06-22T11:00:00+00:00")

        self.assertEqual([point["price_usd"] for point in history], [110])

    def test_guesses_are_persisted_and_resolved(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.save_guess("user", "bitcoin", "up", 100, "guess-1")
        resolved = store.resolve_pending_guesses("bitcoin", 110, point_id="price-2")
        scoreboard = store.guess_scoreboard("bitcoin")

        self.assertEqual(resolved, 1)
        self.assertEqual(scoreboard["user"]["resolved"], 1)
        self.assertEqual(scoreboard["user"]["correct"], 1)

    def test_predictions_are_persisted_and_metrics_are_reproducible(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.record_prediction(
            coin_id="bitcoin",
            model="momentum_classifier",
            status="ready",
            point_id="price-1",
            input_price_usd=100,
            prediction={"direction": "up", "confidence": 0.7, "score": 0.01},
        )
        store.record_prediction(
            coin_id="bitcoin",
            model="basic_lstm",
            status="ready",
            point_id="price-1",
            input_price_usd=100,
            prediction={"predicted_price_usd": 108, "predicted_change_percent": 8.0},
        )
        store.resolve_pending_predictions("bitcoin", 110, point_id="price-2")

        metrics = store.prediction_metrics("bitcoin")

        self.assertEqual(metrics["models"]["momentum_classifier"]["accuracy"], 1.0)
        self.assertEqual(metrics["models"]["basic_lstm"]["mean_absolute_error"], 2.0)

    def test_prediction_metrics_ignore_waiting_predictions(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.record_prediction(
            coin_id="bitcoin",
            model="basic_lstm",
            status="waiting",
            point_id="price-1",
            input_price_usd=100,
            prediction={},
        )

        metrics = store.prediction_metrics("bitcoin")

        self.assertEqual(metrics["models"], {})

    def test_chart_predictions_include_point_id_and_input_price(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.record_prediction(
            coin_id="bitcoin",
            model="momentum_classifier",
            status="ready",
            point_id="2026-06-23T10:00:00+00:00",
            input_price_usd=100,
            prediction={"direction": "up", "confidence": 0.7, "score": 0.01},
        )

        predictions = store.list_chart_predictions("bitcoin", since="2026-06-23T09:00:00+00:00")

        self.assertEqual(len(predictions), 1)
        self.assertEqual(predictions[0]["point_id"], "2026-06-23T10:00:00+00:00")
        self.assertEqual(predictions[0]["input_price_usd"], 100)

    def test_briefings_cache_by_coin_range_and_latest_point(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        briefing = {
            "coin": "bitcoin",
            "range": "1h",
            "generated_at": "2026-06-23T12:00:00+00:00",
            "latest_point_id": "point-1",
            "status": "ready",
            "headline": "Bitcoin is higher over 1H with low local risk.",
            "sections": {"price": "fixture"},
            "metrics": {"risk_level": "low"},
        }

        store.save_briefing("bitcoin", "1h", briefing, latest_point_id="point-1")

        self.assertEqual(store.get_cached_briefing("bitcoin", "1h", "point-1"), briefing)
        self.assertIsNone(store.get_cached_briefing("bitcoin", "1h", "point-2"))

    def test_completed_game_sessions_are_persisted(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        session_id = store.create_game_session(
            coin_id="bitcoin",
            starting_cash=1000,
            starting_coins=1,
            snapshot={"active": True, "user": {"value": 1100}, "model": {"value": 1100}},
        )
        store.complete_game_session(
            session_id,
            {
                "active": True,
                "user": {"value": 1200, "profit_loss": 100},
                "model": {"value": 1150, "profit_loss": 50},
            },
        )

        self.assertEqual(store.game_session_count(), 1)

    def test_game_session_strategy_is_persisted(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.create_game_session(
            coin_id="bitcoin",
            starting_cash=1000,
            starting_coins=0,
            snapshot={"active": True},
            strategy="momentum",
        )

        self.assertEqual(store.latest_game_session()["strategy"], "momentum")

    def test_watchlist_add_list_and_remove_are_persistent(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.upsert_coin("bitcoin", symbol="btc", name="Bitcoin")
        store.add_watchlist_coin("bitcoin")
        store.add_watchlist_coin("bitcoin")

        watchlist = store.list_watchlist()
        self.assertEqual(len(watchlist), 1)
        self.assertEqual(watchlist[0]["id"], "bitcoin")
        self.assertEqual(watchlist[0]["symbol"], "BTC")

        self.assertTrue(store.remove_watchlist_coin("bitcoin"))
        self.assertEqual(store.list_watchlist(), [])

    def test_alert_events_are_deduplicated_and_acknowledged(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        rule_id = store.create_alert_rule("bitcoin", "above", 100)

        first_insert = store.record_alert_event(
            rule_id=rule_id,
            coin_id="bitcoin",
            rule_type="above",
            message="bitcoin above $100",
            trigger_key="above:100:first",
            price_usd=101,
        )
        second_insert = store.record_alert_event(
            rule_id=rule_id,
            coin_id="bitcoin",
            rule_type="above",
            message="bitcoin above $100",
            trigger_key="above:100:first",
            price_usd=101,
        )

        self.assertTrue(first_insert)
        self.assertFalse(second_insert)
        self.assertEqual(len(store.list_alert_rules("bitcoin")), 1)
        self.assertEqual(len(store.list_alert_events("bitcoin")), 1)

        self.assertEqual(store.acknowledge_alert_events("bitcoin"), 1)
        self.assertEqual(store.list_alert_events("bitcoin"), [])

    def test_export_rows_are_filtered_by_coin(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.save_price_point({"coin": "bitcoin", "price_usd": 100, "fetched_at": "2026-06-22T12:00:00+00:00"})
        store.save_price_point({"coin": "ethereum", "price_usd": 200, "fetched_at": "2026-06-22T12:00:00+00:00"})

        rows = store.export_rows("prices", coin_id="bitcoin")

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["coin"], "bitcoin")
        self.assertEqual(rows[0]["price_usd"], 100)

    def test_profiles_create_settings_and_isolate_guess_scoreboards(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        ada_id = store.create_profile("Ada")
        grace_id = store.create_profile("Grace")
        store.save_profile_setting(ada_id, "refresh_interval", "30")

        store.save_guess("user", "bitcoin", "up", 100, "ada-guess", profile_id=ada_id)
        store.save_guess("user", "bitcoin", "down", 100, "grace-guess", profile_id=grace_id)
        store.resolve_pending_guesses("bitcoin", 110, point_id="price-2")

        ada_score = store.guess_scoreboard("bitcoin", profile_id=ada_id)
        grace_score = store.guess_scoreboard("bitcoin", profile_id=grace_id)

        self.assertEqual(store.profile_settings(ada_id)["refresh_interval"], "30")
        self.assertEqual(ada_score["user"]["correct"], 1)
        self.assertEqual(grace_score["user"]["correct"], 0)

    def test_portfolio_holdings_record_transactions_and_isolate_profiles(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        ada_id = store.create_profile("Ada")
        grace_id = store.create_profile("Grace")
        store.upsert_coin("bitcoin", symbol="btc", name="Bitcoin")

        store.set_portfolio_holding(ada_id, "bitcoin", quantity=2, average_cost_usd=90)
        store.set_portfolio_holding(grace_id, "bitcoin", quantity=1, average_cost_usd=100)
        store.set_portfolio_holding(ada_id, "bitcoin", quantity=1.5, average_cost_usd=95)

        ada_holdings = store.list_portfolio_holdings(ada_id)
        grace_holdings = store.list_portfolio_holdings(grace_id)
        ada_transactions = store.list_portfolio_transactions(ada_id)

        self.assertEqual(len(ada_holdings), 1)
        self.assertEqual(ada_holdings[0]["quantity"], 1.5)
        self.assertEqual(ada_holdings[0]["average_cost_usd"], 95)
        self.assertEqual(grace_holdings[0]["quantity"], 1)
        self.assertEqual(len(ada_transactions), 2)
        self.assertEqual(ada_transactions[0]["quantity_delta"], -0.5)
        self.assertEqual(ada_transactions[0]["quantity_after"], 1.5)

    def test_zero_quantity_removes_portfolio_holding_but_records_transaction(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        store.set_portfolio_holding(1, "bitcoin", quantity=2, average_cost_usd=90)
        store.set_portfolio_holding(1, "bitcoin", quantity=0, average_cost_usd=90)

        self.assertEqual(store.list_portfolio_holdings(1), [])
        transactions = store.list_portfolio_transactions(1)
        self.assertEqual(len(transactions), 2)
        self.assertEqual(transactions[0]["quantity_after"], 0)

    def test_game_session_export_can_filter_by_profile(self) -> None:
        temp_dir, store = self.make_store()
        self.addCleanup(temp_dir.cleanup)

        ada_id = store.create_profile("Ada")
        grace_id = store.create_profile("Grace")
        store.create_game_session("bitcoin", 1000, 0, {"active": True}, profile_id=ada_id)
        store.create_game_session("bitcoin", 1000, 0, {"active": True}, profile_id=grace_id)

        rows = store.export_rows("game_sessions", coin_id="bitcoin", profile_id=ada_id)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["profile_id"], ada_id)


if __name__ == "__main__":
    unittest.main()
