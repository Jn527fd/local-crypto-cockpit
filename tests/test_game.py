from __future__ import annotations

import unittest

from crypto_tracker.game import GameError, TradingGame


class TradingGameTests(unittest.TestCase):
    def test_start_and_stop_reset_game_state(self) -> None:
        game = TradingGame()
        started = game.start("bitcoin", current_price=100, starting_cash=1000, starting_coins=1)

        self.assertTrue(started["active"])
        self.assertEqual(started["user"]["value"], 1100)

        stopped = game.stop()

        self.assertFalse(stopped["active"])
        self.assertFalse(game.active)

    def test_user_can_buy_and_sell(self) -> None:
        game = TradingGame()
        game.start("bitcoin", current_price=100, starting_cash=1000, starting_coins=0)
        after_buy = game.buy(amount_usd=200, current_price=100)
        after_sell = game.sell(coin_amount=1, current_price=110)

        self.assertEqual(after_buy["user"]["cash"], 800)
        self.assertEqual(after_buy["user"]["coins"], 2)
        self.assertEqual(after_sell["user"]["cash"], 910)
        self.assertEqual(after_sell["user"]["coins"], 1)

    def test_user_cannot_trade_before_start(self) -> None:
        game = TradingGame()

        with self.assertRaises(GameError):
            game.buy(amount_usd=10, current_price=100)

    def test_model_buys_on_up_signal_once_per_point(self) -> None:
        game = TradingGame()
        game.start("bitcoin", current_price=100, starting_cash=1000, starting_coins=0)
        first = game.model_step(current_price=100, direction="up", point_id="a")
        second = game.model_step(current_price=100, direction="up", point_id="a")

        self.assertEqual(first["model"]["cash"], 750)
        self.assertEqual(first["model"]["coins"], 2.5)
        self.assertEqual(second["model"]["cash"], 750)
        self.assertEqual(second["model"]["coins"], 2.5)

    def test_model_sells_on_down_signal(self) -> None:
        game = TradingGame()
        game.start("bitcoin", current_price=100, starting_cash=0, starting_coins=4)
        snapshot = game.model_step(current_price=100, direction="down", point_id="a")

        self.assertEqual(snapshot["model"]["cash"], 100)
        self.assertEqual(snapshot["model"]["coins"], 3)

    def test_profit_loss_updates_with_price(self) -> None:
        game = TradingGame()
        game.start("bitcoin", current_price=100, starting_cash=0, starting_coins=1)
        snapshot = game.snapshot(current_price=125)

        self.assertEqual(snapshot["user"]["profit_loss"], 25)


if __name__ == "__main__":
    unittest.main()
