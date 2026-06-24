from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from crypto_tracker.prediction import predict_lstm_price


DEFAULT_LOOKBACK = 7
MIN_TRAINING_POINTS = 20
MODEL_NAME = "trained_lstm"


@dataclass(frozen=True)
class PreparedDataset:
    x: list[list[float]]
    y: list[float]
    min_price: float
    max_price: float
    lookback: int

    @property
    def input_shape(self) -> tuple[int, int, int]:
        return (len(self.x), self.lookback, 1)

    @property
    def target_shape(self) -> tuple[int, int]:
        return (len(self.y), 1)


def torch_available() -> bool:
    try:
        import torch  # noqa: F401
    except ImportError:
        return False
    return True


def prepare_lstm_dataset(prices: list[float], lookback: int = DEFAULT_LOOKBACK) -> PreparedDataset:
    clean_prices = [float(price) for price in prices if float(price) > 0]
    if lookback < 2:
        raise ValueError("lookback must be at least 2")
    if len(clean_prices) <= lookback:
        raise ValueError("not enough prices for the requested lookback")

    min_price = min(clean_prices)
    max_price = max(clean_prices)
    scaled = [_scale_price(price, min_price, max_price) for price in clean_prices]
    x_values: list[list[float]] = []
    y_values: list[float] = []
    for index in range(lookback, len(scaled)):
        x_values.append(scaled[index - lookback : index])
        y_values.append(scaled[index])
    return PreparedDataset(x=x_values, y=y_values, min_price=min_price, max_price=max_price, lookback=lookback)


def train_lstm_model(
    history: list[dict[str, Any]],
    coin_id: str,
    model_dir: str | Path,
    epochs: int = 25,
    lookback: int = DEFAULT_LOOKBACK,
) -> dict[str, Any]:
    prices = _prices(history)
    if len(prices) < MIN_TRAINING_POINTS:
        return {
            "ok": False,
            "status": "waiting",
            "error": f"Need at least {MIN_TRAINING_POINTS} stored price points to train.",
            "available_points": len(prices),
        }
    if not torch_available():
        return {
            "ok": False,
            "status": "unavailable",
            "error": "PyTorch is not installed in this runtime. Install Docker dependencies or run inside the app container.",
        }

    import torch
    import torch.nn as nn

    dataset = prepare_lstm_dataset(prices, lookback=lookback)
    x_tensor = torch.tensor(dataset.x, dtype=torch.float32).reshape(dataset.input_shape)
    y_tensor = torch.tensor(dataset.y, dtype=torch.float32).reshape(dataset.target_shape)

    class SmallLSTM(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.lstm = nn.LSTM(input_size=1, hidden_size=8, num_layers=1, batch_first=True)
            self.linear = nn.Linear(8, 1)

        def forward(self, values):
            output, _state = self.lstm(values)
            return self.linear(output[:, -1, :])

    model = SmallLSTM()
    loss_function = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    bounded_epochs = max(1, min(int(epochs), 200))
    losses: list[float] = []

    for _epoch in range(bounded_epochs):
        model.train()
        optimizer.zero_grad()
        prediction = model(x_tensor)
        loss = loss_function(prediction, y_tensor)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))

    paths = model_paths(model_dir, coin_id)
    paths["dir"].mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), paths["weights"])
    metadata = {
        "coin": coin_id,
        "model": MODEL_NAME,
        "lookback": lookback,
        "min_price": dataset.min_price,
        "max_price": dataset.max_price,
        "epochs": bounded_epochs,
        "training_points": len(prices),
        "final_loss": losses[-1],
    }
    paths["metadata"].write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {"ok": True, "status": "trained", **metadata}


def predict_trained_lstm_or_fallback(
    history: list[dict[str, Any]],
    coin_id: str,
    model_dir: str | Path,
) -> dict[str, Any]:
    fallback = predict_lstm_price(history)
    paths = model_paths(model_dir, coin_id)
    if not paths["weights"].exists() or not paths["metadata"].exists():
        fallback["fallback_used"] = True
        fallback["message"] = fallback.get("message", "Using baseline fallback until a trained LSTM is available.")
        return fallback
    if not torch_available():
        fallback["fallback_used"] = True
        fallback["message"] = "PyTorch unavailable; using baseline fallback."
        return fallback

    prices = _prices(history)
    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    lookback = int(metadata["lookback"])
    if len(prices) < lookback:
        fallback["fallback_used"] = True
        fallback["message"] = f"Need {lookback} prices for trained LSTM inference."
        return fallback

    import torch
    import torch.nn as nn

    class SmallLSTM(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.lstm = nn.LSTM(input_size=1, hidden_size=8, num_layers=1, batch_first=True)
            self.linear = nn.Linear(8, 1)

        def forward(self, values):
            output, _state = self.lstm(values)
            return self.linear(output[:, -1, :])

    model = SmallLSTM()
    model.load_state_dict(torch.load(paths["weights"], map_location="cpu"))
    model.eval()
    min_price = float(metadata["min_price"])
    max_price = float(metadata["max_price"])
    scaled_window = [_scale_price(price, min_price, max_price) for price in prices[-lookback:]]
    x_tensor = torch.tensor(scaled_window, dtype=torch.float32).reshape(1, lookback, 1)
    with torch.no_grad():
        predicted_scaled = float(model(x_tensor).item())
    predicted_price = _inverse_scale(predicted_scaled, min_price, max_price)
    current_price = prices[-1]
    predicted_change = ((predicted_price - current_price) / current_price) * 100
    return {
        "status": "ready",
        "model": MODEL_NAME,
        "predicted_price_usd": round(predicted_price, 8),
        "predicted_change_percent": round(predicted_change, 6),
        "input_points": len(prices),
        "fallback_used": False,
        "training_points": metadata.get("training_points"),
    }


def model_paths(model_dir: str | Path, coin_id: str) -> dict[str, Path]:
    directory = Path(model_dir)
    safe_coin = re.sub(r"[^a-z0-9_-]+", "_", coin_id.strip().lower())
    return {
        "dir": directory,
        "weights": directory / f"{safe_coin}_lstm.pt",
        "metadata": directory / f"{safe_coin}_lstm.json",
    }


def _prices(history: list[dict[str, Any]]) -> list[float]:
    prices: list[float] = []
    for point in history:
        try:
            price = float(point["price_usd"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(price) and price > 0:
            prices.append(price)
    return prices


def _scale_price(price: float, min_price: float, max_price: float) -> float:
    if max_price == min_price:
        return 0.0
    return ((price - min_price) / (max_price - min_price)) * 2 - 1


def _inverse_scale(value: float, min_price: float, max_price: float) -> float:
    if max_price == min_price:
        return min_price
    return ((value + 1) / 2) * (max_price - min_price) + min_price
