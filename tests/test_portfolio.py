from __future__ import annotations

import unittest

from crypto_tracker.portfolio import PortfolioError, build_portfolio_summary, normalize_holding_input


class PortfolioTests(unittest.TestCase):
    def test_normalize_holding_input_accepts_valid_manual_holding(self) -> None:
        holding = normalize_holding_input(" Bitcoin ", "1.25", "40000")

        self.assertEqual(holding["coin"], "bitcoin")
        self.assertEqual(holding["quantity"], 1.25)
        self.assertEqual(holding["average_cost_usd"], 40000.0)

    def test_normalize_holding_input_rejects_negative_values(self) -> None:
        with self.assertRaisesRegex(PortfolioError, "Quantity cannot be negative"):
            normalize_holding_input("bitcoin", -1, 40000)

        with self.assertRaisesRegex(PortfolioError, "Average cost cannot be negative"):
            normalize_holding_input("bitcoin", 1, -40000)

    def test_summary_calculates_value_allocation_and_profit_loss(self) -> None:
        holdings = [
            {
                "coin": "bitcoin",
                "symbol": "BTC",
                "name": "Bitcoin",
                "quantity": 2,
                "average_cost_usd": 90,
                "updated_at": "2026-06-23T10:00:00+00:00",
            },
            {
                "coin": "ethereum",
                "symbol": "ETH",
                "name": "Ethereum",
                "quantity": 4,
                "average_cost_usd": 40,
                "updated_at": "2026-06-23T10:01:00+00:00",
            },
        ]
        prices = {
            "bitcoin": {"coin": "bitcoin", "price_usd": 100, "fetched_at": "now"},
            "ethereum": {"coin": "ethereum", "price_usd": 50, "fetched_at": "now"},
        }

        summary = build_portfolio_summary(holdings, prices)

        self.assertEqual(summary["total_value_usd"], 400)
        self.assertEqual(summary["total_cost_basis_usd"], 340)
        self.assertEqual(summary["total_profit_loss_usd"], 60)
        self.assertEqual(summary["total_profit_loss_percent"], 17.6471)
        self.assertEqual([row["coin"] for row in summary["holdings"]], ["bitcoin", "ethereum"])
        self.assertEqual(summary["holdings"][0]["allocation_percent"], 50.0)

    def test_summary_keeps_unpriced_holdings_without_crashing(self) -> None:
        holdings = [
            {
                "coin": "bitcoin",
                "symbol": "BTC",
                "name": "Bitcoin",
                "quantity": 2,
                "average_cost_usd": 90,
                "updated_at": "2026-06-23T10:00:00+00:00",
            }
        ]

        summary = build_portfolio_summary(holdings, {"bitcoin": {"coin": "bitcoin", "error": "unavailable"}})

        self.assertEqual(summary["total_value_usd"], 0)
        self.assertEqual(summary["unpriced_holding_count"], 1)
        self.assertIsNone(summary["holdings"][0]["value_usd"])
        self.assertEqual(summary["holdings"][0]["price_error"], "unavailable")


if __name__ == "__main__":
    unittest.main()
