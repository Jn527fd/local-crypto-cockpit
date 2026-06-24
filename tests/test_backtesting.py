from __future__ import annotations

import unittest

from crypto_tracker.backtesting import BacktestError, run_backtest


def history_from_prices(prices: list[float]) -> list[dict[str, object]]:
    return [
        {"coin": "bitcoin", "price_usd": price, "fetched_at": f"2026-06-22T12:{index:02d}:00+00:00"}
        for index, price in enumerate(prices)
    ]


class BacktestingTests(unittest.TestCase):
    def test_backtest_returns_summary_without_future_leak(self) -> None:
        result = run_backtest(history_from_prices([100, 101, 102, 103, 104, 103, 102, 101]), lookback=3)

        self.assertEqual(result["points"], 8)
        self.assertGreater(result["evaluated_predictions"], 0)
        self.assertIn("win_rate", result)
        self.assertIn("profit_loss", result)
        self.assertLessEqual(len(result["recent_trades"]), 8)

    def test_backtest_rejects_short_history(self) -> None:
        with self.assertRaises(BacktestError):
            run_backtest(history_from_prices([100, 101, 102]), lookback=3)

    def test_backtest_rejects_negative_starting_cash(self) -> None:
        with self.assertRaises(BacktestError):
            run_backtest(history_from_prices([100, 101, 102, 103, 104, 105]), starting_cash=-1, lookback=3)

    def test_backtest_uses_selected_strategy(self) -> None:
        result = run_backtest(history_from_prices([100, 100, 100, 110, 111, 112, 113]), lookback=3, strategy="hold")

        self.assertEqual(result["strategy"], "hold")
        self.assertEqual(result["trades"], 0)


if __name__ == "__main__":
    unittest.main()
