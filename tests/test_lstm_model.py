from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from crypto_tracker.models.lstm import (
    MIN_TRAINING_POINTS,
    prepare_lstm_dataset,
    predict_trained_lstm_or_fallback,
    torch_available,
    train_lstm_model,
)


def history_from_prices(prices: list[float]) -> list[dict[str, float]]:
    return [{"coin": "bitcoin", "price_usd": price} for price in prices]


class LstmModelTests(unittest.TestCase):
    def test_prepare_lstm_dataset_shapes_windows(self) -> None:
        dataset = prepare_lstm_dataset([100, 101, 102, 103, 104], lookback=3)

        self.assertEqual(dataset.input_shape, (2, 3, 1))
        self.assertEqual(dataset.target_shape, (2, 1))
        self.assertEqual(len(dataset.x[0]), 3)

    def test_prepare_lstm_dataset_rejects_too_few_prices(self) -> None:
        with self.assertRaises(ValueError):
            prepare_lstm_dataset([100, 101], lookback=3)

    def test_predict_uses_fallback_when_no_weights_exist(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = predict_trained_lstm_or_fallback(history_from_prices([100, 101, 102, 103, 104, 105]), "bitcoin", temp_dir)

        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["model"], "basic_lstm")

    def test_train_reports_waiting_when_history_is_too_short(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = train_lstm_model(history_from_prices([100, 101, 102]), "bitcoin", temp_dir)

        self.assertFalse(result["ok"])
        self.assertEqual(result["available_points"], 3)

    def test_train_reports_unavailable_without_torch(self) -> None:
        if torch_available():
            self.skipTest("Local runtime has PyTorch; unavailable-path test is not applicable.")
        prices = [100 + index for index in range(MIN_TRAINING_POINTS)]

        with tempfile.TemporaryDirectory() as temp_dir:
            result = train_lstm_model(history_from_prices(prices), "bitcoin", Path(temp_dir), epochs=1)

        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
