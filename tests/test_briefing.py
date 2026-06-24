from __future__ import annotations

import unittest

from crypto_tracker.briefing import build_market_briefing


class MarketBriefingTests(unittest.TestCase):
    def test_build_market_briefing_returns_snapshot_from_fixture_data(self) -> None:
        payload = build_market_briefing(
            coin_id="bitcoin",
            range_name="1h",
            generated_at="2026-06-23T12:00:00+00:00",
            history=[
                {"coin": "bitcoin", "fetched_at": "2026-06-23T11:00:00+00:00", "price_usd": 100},
                {"coin": "bitcoin", "fetched_at": "2026-06-23T11:30:00+00:00", "price_usd": 105},
                {"coin": "bitcoin", "fetched_at": "2026-06-23T12:00:00+00:00", "price_usd": 110},
            ],
            prediction_metrics={
                "models": {
                    "momentum_classifier": {
                        "average_confidence": 0.72,
                        "resolved": 3,
                        "accuracy": 0.6667,
                    }
                }
            },
            alert_events=[{"message": "bitcoin above $100"}],
        )

        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["headline"], "Bitcoin is higher over 1H with high local risk.")
        self.assertEqual(
            payload["sections"],
            {
                "price": "Bitcoin last traded at $110.00, up +10.00% over 1H from 3 local points.",
                "trend": "Trend is positive; local prices rose from $100.00 to $110.00.",
                "risk": "Risk is high because the selected range spans 10.00% between $100.00 and $110.00.",
                "alerts": "1 unacknowledged alert event is stored; latest: bitcoin above $100.",
                "model_confidence": "Classifier confidence averages 72.00% with 66.67% accuracy across 3 resolved predictions.",
            },
        )
        self.assertEqual(payload["metrics"]["risk_level"], "high")

    def test_build_market_briefing_waits_without_local_history(self) -> None:
        payload = build_market_briefing(
            coin_id="bitcoin",
            range_name="1h",
            history=[],
            generated_at="2026-06-23T12:00:00+00:00",
        )

        self.assertEqual(payload["status"], "waiting")
        self.assertEqual(payload["headline"], "Bitcoin briefing is waiting for local price data.")
        self.assertEqual(payload["metrics"]["point_count"], 0)


if __name__ == "__main__":
    unittest.main()
