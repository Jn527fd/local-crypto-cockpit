from __future__ import annotations

import csv
from io import StringIO
from typing import Any


EXPORT_FIELDS = {
    "prices": ["coin", "timestamp", "price_usd", "change_24h", "source", "created_at"],
    "guesses": [
        "profile_id",
        "source",
        "coin",
        "direction",
        "price_at_prediction",
        "point_id",
        "created_at",
        "resolved_at",
        "price_at_resolution",
        "actual_direction",
        "correct",
    ],
    "predictions": [
        "coin",
        "model",
        "status",
        "point_id",
        "input_price_usd",
        "predicted_price_usd",
        "predicted_change_percent",
        "direction",
        "confidence",
        "score",
        "created_at",
        "resolved_at",
        "price_at_resolution",
        "actual_direction",
        "correct",
        "absolute_error",
    ],
    "game_sessions": [
        "profile_id",
        "coin",
        "started_at",
        "stopped_at",
        "strategy",
        "starting_cash",
        "starting_coins",
        "user_final_value",
        "model_final_value",
        "user_profit_loss",
        "model_profit_loss",
        "status",
    ],
}


class ExportError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def normalize_export_dataset(dataset: str | None) -> str:
    normalized = (dataset or "").strip().lower()
    if normalized not in EXPORT_FIELDS:
        raise ExportError("Unsupported export dataset.")
    return normalized


def rows_to_csv(dataset: str, rows: list[dict[str, Any]]) -> str:
    normalized = normalize_export_dataset(dataset)
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=EXPORT_FIELDS[normalized], extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return output.getvalue()


def build_markdown_report(
    coin_id: str,
    metrics: dict[str, Any],
    accuracy: dict[str, Any],
    game_sessions: list[dict[str, Any]],
    alert_events: list[dict[str, Any]],
) -> str:
    classifier = metrics.get("models", {}).get("momentum_classifier", {})
    lstm = metrics.get("models", {}).get("trained_lstm") or metrics.get("models", {}).get("basic_lstm", {})
    user = accuracy.get("user", {})
    model = accuracy.get("classifier", {})

    lines = [
        f"# Crypto Tracker Report: {coin_id}",
        "",
        "## Accuracy",
        f"- User guesses: {_format_accuracy(user)}",
        f"- Classifier guesses: {_format_accuracy(model)}",
        "",
        "## Model Metrics",
        f"- Classifier accuracy: {_format_optional_percent(classifier.get('accuracy'))}",
        f"- Classifier resolved predictions: {classifier.get('resolved', 0)}",
        f"- LSTM mean absolute error: {_format_optional_number(lstm.get('mean_absolute_error'))}",
        f"- LSTM resolved predictions: {lstm.get('resolved', 0)}",
        "",
        "## Trading Game",
        f"- Completed sessions in export window: {len(game_sessions)}",
        f"- Best user profit/loss: {_best_profit_loss(game_sessions, 'user_profit_loss')}",
        f"- Best model profit/loss: {_best_profit_loss(game_sessions, 'model_profit_loss')}",
        "",
        "## Alerts",
        f"- Active/unacknowledged alert events: {len(alert_events)}",
        "",
        "## Notes",
        "- This local report is generated from SQLite data stored by the app.",
        "- Predictions and game outcomes are educational signals, not financial advice.",
        "",
    ]
    return "\n".join(lines)


def _format_accuracy(summary: dict[str, Any]) -> str:
    resolved = int(summary.get("resolved") or 0)
    correct = int(summary.get("correct") or 0)
    accuracy = summary.get("accuracy")
    if resolved == 0 or accuracy is None:
        return "no resolved guesses yet"
    return f"{_format_optional_percent(accuracy)} ({correct}/{resolved})"


def _format_optional_percent(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value) * 100:.1f}%"


def _format_optional_number(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.6f}"


def _best_profit_loss(rows: list[dict[str, Any]], field: str) -> str:
    values = [float(row[field]) for row in rows if row.get(field) is not None]
    if not values:
        return "n/a"
    return f"{max(values):.2f}"
