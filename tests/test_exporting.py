from __future__ import annotations

import unittest

from crypto_tracker.exporting import ExportError, build_markdown_report, normalize_export_dataset, rows_to_csv


class ExportingTests(unittest.TestCase):
    def test_rows_to_csv_writes_known_headers(self) -> None:
        csv_body = rows_to_csv(
            "prices",
            [{"coin": "bitcoin", "timestamp": "t1", "price_usd": 100, "change_24h": 1, "source": "live", "created_at": "t1"}],
        )

        self.assertTrue(csv_body.startswith("coin,timestamp,price_usd,change_24h,source,created_at"))
        self.assertIn("bitcoin,t1,100,1,live,t1", csv_body)

    def test_profile_exports_include_profile_id(self) -> None:
        csv_body = rows_to_csv("guesses", [{"profile_id": 2, "source": "user", "coin": "bitcoin"}])

        self.assertTrue(csv_body.startswith("profile_id,source,coin"))
        self.assertIn("2,user,bitcoin", csv_body)

    def test_unknown_export_dataset_is_rejected(self) -> None:
        with self.assertRaises(ExportError):
            normalize_export_dataset("secrets")

    def test_markdown_report_summarizes_performance(self) -> None:
        report = build_markdown_report(
            coin_id="bitcoin",
            metrics={
                "models": {
                    "momentum_classifier": {"accuracy": 0.75, "resolved": 4},
                    "basic_lstm": {"mean_absolute_error": 2.5, "resolved": 3},
                }
            },
            accuracy={
                "user": {"accuracy": 0.5, "correct": 1, "resolved": 2},
                "classifier": {"accuracy": 0.75, "correct": 3, "resolved": 4},
            },
            game_sessions=[{"user_profit_loss": 10, "model_profit_loss": 5}],
            alert_events=[{"message": "bitcoin above"}],
        )

        self.assertIn("# Crypto Tracker Report: bitcoin", report)
        self.assertIn("75.0%", report)
        self.assertIn("Best user profit/loss: 10.00", report)


if __name__ == "__main__":
    unittest.main()
