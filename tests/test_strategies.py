from __future__ import annotations

import unittest

from crypto_tracker.strategies import StrategyError, decide_direction, normalize_strategy, strategy_options


def history_from_prices(prices: list[float]) -> list[dict[str, object]]:
    return [
        {"coin": "bitcoin", "price_usd": price, "fetched_at": f"2026-06-22T12:{index:02d}:00+00:00"}
        for index, price in enumerate(prices)
    ]


class StrategyTests(unittest.TestCase):
    def test_strategy_options_include_required_strategies(self) -> None:
        ids = {strategy["id"] for strategy in strategy_options()}

        self.assertIn("classifier", ids)
        self.assertIn("momentum", ids)
        self.assertIn("mean_reversion", ids)
        self.assertIn("hold", ids)
        self.assertIn("random_baseline", ids)

    def test_momentum_uses_recent_direction(self) -> None:
        decision = decide_direction("momentum", history_from_prices([100, 101, 103]))

        self.assertEqual(decision["direction"], "up")

    def test_mean_reversion_sells_when_price_is_above_recent_average(self) -> None:
        decision = decide_direction("mean_reversion", history_from_prices([100, 100, 100, 110]))

        self.assertEqual(decision["direction"], "down")

    def test_hold_strategy_holds(self) -> None:
        decision = decide_direction("hold", history_from_prices([100, 101, 102]))

        self.assertEqual(decision["direction"], "hold")

    def test_unknown_strategy_is_rejected(self) -> None:
        with self.assertRaises(StrategyError):
            normalize_strategy("future-strategy")


if __name__ == "__main__":
    unittest.main()
