from __future__ import annotations

import unittest

from crypto_tracker.prediction import classify_direction, predict_lstm_price


def history_from_prices(prices: list[float]) -> list[dict[str, float]]:
    return [{"coin": "bitcoin", "price_usd": price} for price in prices]


class PredictionTests(unittest.TestCase):
    def test_lstm_prediction_waits_for_enough_points(self) -> None:
        result = predict_lstm_price(history_from_prices([10, 11, 12]))

        self.assertEqual(result["status"], "waiting")
        self.assertEqual(result["required_points"], 5)

    def test_lstm_prediction_returns_price_value(self) -> None:
        result = predict_lstm_price(history_from_prices([100, 101, 102, 103, 104, 105]))

        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["model"], "basic_lstm")
        self.assertGreater(result["predicted_price_usd"], 0)
        self.assertIn("predicted_change_percent", result)

    def test_classifier_waits_for_enough_points(self) -> None:
        result = classify_direction(history_from_prices([10, 11]))

        self.assertEqual(result["status"], "waiting")
        self.assertEqual(result["required_points"], 3)

    def test_classifier_predicts_up_for_positive_momentum(self) -> None:
        result = classify_direction(history_from_prices([10, 10.5, 11.0, 12.0]))

        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["direction"], "up")
        self.assertGreaterEqual(result["confidence"], 0.5)

    def test_classifier_predicts_down_for_negative_momentum(self) -> None:
        result = classify_direction(history_from_prices([12.0, 11.0, 10.5, 10.0]))

        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["direction"], "down")
        self.assertGreaterEqual(result["confidence"], 0.5)


if __name__ == "__main__":
    unittest.main()
