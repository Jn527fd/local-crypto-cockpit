from __future__ import annotations

from typing import Any

from crypto_tracker.price_service import normalize_coin_id


class PortfolioError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def normalize_holding_input(
    coin_id: str | None,
    quantity: Any,
    average_cost_usd: Any,
) -> dict[str, float | str]:
    normalized_coin_id = normalize_coin_id(coin_id)
    return {
        "coin": normalized_coin_id,
        "quantity": _non_negative_float(quantity, "Quantity"),
        "average_cost_usd": _non_negative_float(average_cost_usd, "Average cost"),
    }


def build_portfolio_summary(
    holdings: list[dict[str, Any]],
    price_points: dict[str, dict[str, Any] | None],
    transactions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    rows = [_holding_summary(holding, price_points.get(str(holding["coin"]))) for holding in holdings]
    total_value = sum(float(row["value_usd"]) for row in rows if row["value_usd"] is not None)
    priced_cost_basis = sum(float(row["cost_basis_usd"]) for row in rows if row["value_usd"] is not None)
    total_cost_basis = sum(float(row["cost_basis_usd"]) for row in rows)
    total_profit_loss = total_value - priced_cost_basis
    unpriced_holdings = len([row for row in rows if row["value_usd"] is None])

    for row in rows:
        value = row["value_usd"]
        row["allocation_percent"] = round((float(value) / total_value) * 100, 4) if value is not None and total_value > 0 else None

    rows.sort(key=lambda row: float(row["value_usd"] or 0), reverse=True)
    return {
        "holdings": rows,
        "transactions": transactions or [],
        "total_value_usd": round(total_value, 8),
        "total_cost_basis_usd": round(total_cost_basis, 8),
        "priced_cost_basis_usd": round(priced_cost_basis, 8),
        "total_profit_loss_usd": round(total_profit_loss, 8),
        "total_profit_loss_percent": round((total_profit_loss / priced_cost_basis) * 100, 4) if priced_cost_basis > 0 else None,
        "holding_count": len(rows),
        "priced_holding_count": len(rows) - unpriced_holdings,
        "unpriced_holding_count": unpriced_holdings,
    }


def _holding_summary(holding: dict[str, Any], price_point: dict[str, Any] | None) -> dict[str, Any]:
    quantity = float(holding["quantity"])
    average_cost = float(holding["average_cost_usd"])
    cost_basis = quantity * average_cost
    current_price = _price_or_none(price_point)
    value = quantity * current_price if current_price is not None else None
    profit_loss = value - cost_basis if value is not None else None

    return {
        "coin": holding["coin"],
        "symbol": holding.get("symbol", ""),
        "name": holding.get("name") or holding["coin"],
        "quantity": quantity,
        "average_cost_usd": average_cost,
        "cost_basis_usd": round(cost_basis, 8),
        "current_price_usd": current_price,
        "value_usd": round(value, 8) if value is not None else None,
        "profit_loss_usd": round(profit_loss, 8) if profit_loss is not None else None,
        "profit_loss_percent": round((profit_loss / cost_basis) * 100, 4) if profit_loss is not None and cost_basis > 0 else None,
        "allocation_percent": None,
        "price_fetched_at": price_point.get("fetched_at") if price_point else None,
        "price_error": price_point.get("error") if price_point else "No price available.",
        "updated_at": holding["updated_at"],
    }


def _price_or_none(price_point: dict[str, Any] | None) -> float | None:
    if not price_point:
        return None
    try:
        price = float(price_point["price_usd"])
    except (KeyError, TypeError, ValueError):
        return None
    return price if price > 0 else None


def _non_negative_float(value: Any, label: str) -> float:
    try:
        converted = float(value)
    except (TypeError, ValueError) as exc:
        raise PortfolioError(f"{label} must be a number.") from exc
    if converted < 0:
        raise PortfolioError(f"{label} cannot be negative.")
    return converted
