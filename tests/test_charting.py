from __future__ import annotations

import unittest

from crypto_tracker.charting import (
    alert_event_overlays,
    build_chart_payload,
    parse_comparison_coins,
    prediction_overlays,
)


class ChartingTests(unittest.TestCase):
    def test_build_chart_payload_includes_summary_volume_and_comparisons(self) -> None:
        base_prices = [
            {"coin": "bitcoin", "fetched_at": "2026-06-23T10:00:00+00:00", "price_usd": 100, "change_24h": None},
            {"coin": "bitcoin", "fetched_at": "2026-06-23T10:01:00+00:00", "price_usd": 110, "change_24h": None},
        ]
        comparison_prices = [
            {"coin": "ethereum", "fetched_at": "2026-06-23T10:00:00+00:00", "price_usd": 50, "change_24h": None},
            {"coin": "ethereum", "fetched_at": "2026-06-23T10:01:00+00:00", "price_usd": 55, "change_24h": None},
        ]

        payload = build_chart_payload(
            coin_id="bitcoin",
            range_name="1h",
            prices=base_prices,
            comparisons={"ethereum": comparison_prices},
        )

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["summary"]["min_price_usd"], 100)
        self.assertEqual(payload["summary"]["max_price_usd"], 110)
        self.assertEqual(payload["summary"]["price_change_percent"], 10)
        self.assertFalse(payload["volume"]["available"])
        self.assertEqual(payload["comparisons"][0]["coin"], "ethereum")
        self.assertEqual(payload["comparisons"][0]["series"][1]["change_percent"], 10)

    def test_overlay_helpers_shape_alerts_and_predictions_for_chart_annotations(self) -> None:
        alerts = alert_event_overlays(
            [
                {
                    "rule_type": "above",
                    "created_at": "2026-06-23T10:00:00+00:00",
                    "price_usd": 101,
                    "message": "bitcoin above 100",
                }
            ]
        )
        predictions = prediction_overlays(
            [
                {
                    "model": "momentum_classifier",
                    "point_id": "2026-06-23T10:01:00+00:00",
                    "input_price_usd": 102,
                    "direction": "up",
                }
            ]
        )

        payload = build_chart_payload("bitcoin", "1h", [], overlays=alerts + predictions)

        self.assertEqual(payload["overlays"][0]["type"], "alert")
        self.assertEqual(payload["overlays"][1]["label"], "Prediction UP")

    def test_parse_comparison_coins_removes_base_duplicates_and_limits_count(self) -> None:
        comparisons = parse_comparison_coins("bitcoin,ethereum,solana,ethereum,cardano,dogecoin", "bitcoin")

        self.assertEqual(comparisons, ["ethereum", "solana", "cardano"])


if __name__ == "__main__":
    unittest.main()
