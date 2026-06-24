from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class GameError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass
class Portfolio:
    cash: float
    coins: float


class TradingGame:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.active = False
        self.coin_id: str | None = None
        self.user = Portfolio(cash=0.0, coins=0.0)
        self.model = Portfolio(cash=0.0, coins=0.0)
        self.initial_user_value = 0.0
        self.initial_model_value = 0.0
        self.last_price = 0.0
        self.last_user_action = "none"
        self.last_model_action = "none"
        self.last_model_point_id: str | None = None
        self.model_strategy = "classifier"

    def start(
        self,
        coin_id: str,
        current_price: float,
        starting_cash: float = 10000,
        starting_coins: float = 0,
        model_strategy: str = "classifier",
    ) -> dict[str, Any]:
        price = _positive_float(current_price, "Current price")
        cash = _non_negative_float(starting_cash, "Starting cash")
        coins = _non_negative_float(starting_coins, "Starting coins")

        self.active = True
        self.coin_id = coin_id.strip().lower()
        self.user = Portfolio(cash=cash, coins=coins)
        self.model = Portfolio(cash=cash, coins=coins)
        self.initial_user_value = cash + coins * price
        self.initial_model_value = cash + coins * price
        self.last_price = price
        self.last_user_action = "started"
        self.last_model_action = "started"
        self.last_model_point_id = None
        self.model_strategy = model_strategy
        return self.snapshot(price)

    def stop(self) -> dict[str, Any]:
        self.reset()
        return self.snapshot()

    def is_active_for(self, coin_id: str) -> bool:
        return self.active and self.coin_id == coin_id.strip().lower()

    def buy(self, amount_usd: float, current_price: float) -> dict[str, Any]:
        self._require_active()
        price = _positive_float(current_price, "Current price")
        requested_amount = _positive_float(amount_usd, "Buy amount")
        spend = min(requested_amount, self.user.cash)
        if spend <= 0:
            raise GameError("No cash available to buy.")

        self.user.cash -= spend
        self.user.coins += spend / price
        self.last_price = price
        self.last_user_action = f"bought ${spend:.2f}"
        return self.snapshot(price)

    def sell(self, coin_amount: float, current_price: float) -> dict[str, Any]:
        self._require_active()
        price = _positive_float(current_price, "Current price")
        requested_coins = _positive_float(coin_amount, "Sell amount")
        coins_to_sell = min(requested_coins, self.user.coins)
        if coins_to_sell <= 0:
            raise GameError("No coins available to sell.")

        self.user.coins -= coins_to_sell
        self.user.cash += coins_to_sell * price
        self.last_price = price
        self.last_user_action = f"sold {coins_to_sell:.8f}"
        return self.snapshot(price)

    def model_step(self, current_price: float, direction: str, point_id: str | None = None) -> dict[str, Any]:
        self._require_active()
        if point_id and self.last_model_point_id == point_id:
            return self.snapshot(current_price)

        price = _positive_float(current_price, "Current price")
        normalized_direction = direction.strip().lower()
        if normalized_direction == "up":
            spend = self.model.cash * 0.25
            if spend > 0:
                self.model.cash -= spend
                self.model.coins += spend / price
                self.last_model_action = f"bought ${spend:.2f}"
            else:
                self.last_model_action = "held"
        elif normalized_direction == "down":
            coins_to_sell = self.model.coins * 0.25
            if coins_to_sell > 0:
                self.model.coins -= coins_to_sell
                self.model.cash += coins_to_sell * price
                self.last_model_action = f"sold {coins_to_sell:.8f}"
            else:
                self.last_model_action = "held"
        else:
            self.last_model_action = "held"

        self.last_price = price
        self.last_model_point_id = point_id
        return self.snapshot(price)

    def snapshot(self, current_price: float | None = None) -> dict[str, Any]:
        price = float(current_price if current_price is not None else self.last_price)
        if not self.active:
            return {"active": False}

        return {
            "active": True,
            "coin": self.coin_id,
            "current_price": price,
            "model_strategy": self.model_strategy,
            "user": self._portfolio_snapshot(self.user, price, self.initial_user_value),
            "model": self._portfolio_snapshot(self.model, price, self.initial_model_value),
            "last_user_action": self.last_user_action,
            "last_model_action": self.last_model_action,
        }

    def _portfolio_snapshot(self, portfolio: Portfolio, current_price: float, initial_value: float) -> dict[str, float]:
        value = portfolio.cash + portfolio.coins * current_price
        return {
            "cash": round(portfolio.cash, 2),
            "coins": round(portfolio.coins, 8),
            "value": round(value, 2),
            "profit_loss": round(value - initial_value, 2),
        }

    def _require_active(self) -> None:
        if not self.active:
            raise GameError("Start the game before trading.")


def _positive_float(value: float, label: str) -> float:
    converted = float(value)
    if converted <= 0:
        raise GameError(f"{label} must be greater than zero.")
    return converted


def _non_negative_float(value: float, label: str) -> float:
    converted = float(value)
    if converted < 0:
        raise GameError(f"{label} cannot be negative.")
    return converted
