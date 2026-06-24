from __future__ import annotations

from typing import Any, cast


ALERT_TYPES = {
    "above": {"name": "Price above", "threshold_required": True},
    "below": {"name": "Price below", "threshold_required": True},
    "percent_change": {"name": "Percent move", "threshold_required": True},
    "classifier_flip": {"name": "Classifier flip", "threshold_required": False},
}


class AlertError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def alert_type_options() -> list[dict[str, Any]]:
    return [{"id": alert_type, **details} for alert_type, details in ALERT_TYPES.items()]


def normalize_alert_type(rule_type: str | None) -> str:
    normalized = (rule_type or "").strip().lower()
    if normalized not in ALERT_TYPES:
        raise AlertError("Unknown alert type.")
    return normalized


def validate_alert_threshold(rule_type: str, threshold: Any) -> float | None:
    normalized_type = normalize_alert_type(rule_type)
    if not ALERT_TYPES[normalized_type]["threshold_required"]:
        return None
    try:
        value = float(threshold)
    except (TypeError, ValueError) as exc:
        raise AlertError("Alert threshold must be a number.") from exc
    if value <= 0:
        raise AlertError("Alert threshold must be greater than zero.")
    return value


def evaluate_alert_rules(
    rules: list[dict[str, Any]],
    current_price: float,
    previous_price: float | None,
    current_direction: str | None,
    previous_direction: str | None,
    timestamp: str,
) -> list[dict[str, Any]]:
    price = float(current_price)
    previous = None if previous_price is None else float(previous_price)
    events: list[dict[str, Any]] = []

    for rule in rules:
        rule_type = normalize_alert_type(str(rule["type"]))
        threshold = rule.get("threshold")
        threshold_value = cast(float | int | str, threshold)
        triggered = False
        detail = ""

        if rule_type == "above":
            level = float(threshold_value)
            triggered = price >= level and (previous is None or previous < level)
            detail = f"above ${level:,.6f}"
        elif rule_type == "below":
            level = float(threshold_value)
            triggered = price <= level and (previous is None or previous > level)
            detail = f"below ${level:,.6f}"
        elif rule_type == "percent_change" and previous and previous > 0:
            level = float(threshold_value)
            move = ((price - previous) / previous) * 100
            triggered = abs(move) >= level
            detail = f"moved {move:+.2f}%"
        elif rule_type == "classifier_flip":
            current = _direction_or_none(current_direction)
            previous_direction = _direction_or_none(previous_direction)
            triggered = current is not None and previous_direction is not None and current != previous_direction
            detail = f"classifier flipped {previous_direction} to {current}"

        if not triggered:
            continue

        coin_id = str(rule["coin"])
        events.append(
            {
                "rule_id": int(rule["id"]),
                "coin": coin_id,
                "type": rule_type,
                "message": f"{coin_id} {detail}",
                "trigger_key": f"{rule_type}:{threshold}:{timestamp}:{detail}",
                "price_usd": price,
            }
        )

    return events


def _direction_or_none(value: str | None) -> str | None:
    normalized = (value or "").strip().lower()
    return normalized if normalized in {"up", "down"} else None
