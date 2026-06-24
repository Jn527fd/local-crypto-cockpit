from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


VALID_DIRECTIONS = {"up", "down"}


class AccuracyTrackerError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass
class AccuracyRecord:
    id: int
    source: str
    coin: str
    direction: str
    price_at_prediction: float
    created_at: str
    point_id: str | None = None
    resolved_at: str | None = None
    price_at_resolution: float | None = None
    actual_direction: str | None = None
    correct: bool | None = None


class AccuracyTracker:
    def __init__(self, max_records: int = 500) -> None:
        self.max_records = max_records
        self._records: list[AccuracyRecord] = []
        self._next_id = 1

    def record(
        self,
        source: str,
        coin_id: str,
        direction: str,
        price_at_prediction: float,
        point_id: str | None = None,
    ) -> dict[str, Any]:
        normalized_direction = direction.strip().lower()
        if normalized_direction not in VALID_DIRECTIONS:
            raise AccuracyTrackerError("Direction must be up or down.")

        normalized_source = source.strip().lower()
        normalized_coin = coin_id.strip().lower()
        price = float(price_at_prediction)

        if point_id:
            for record in reversed(self._records):
                if record.source == normalized_source and record.coin == normalized_coin and record.point_id == point_id:
                    return asdict(record)

        record = AccuracyRecord(
            id=self._next_id,
            source=normalized_source,
            coin=normalized_coin,
            direction=normalized_direction,
            price_at_prediction=price,
            created_at=_utc_now(),
            point_id=point_id,
        )
        self._next_id += 1
        self._records.append(record)
        if len(self._records) > self.max_records:
            self._records = self._records[-self.max_records :]
        return asdict(record)

    def resolve(self, coin_id: str, current_price: float, point_id: str | None = None) -> list[dict[str, Any]]:
        normalized_coin = coin_id.strip().lower()
        price = float(current_price)
        resolved: list[dict[str, Any]] = []

        for record in self._records:
            if record.coin != normalized_coin or record.resolved_at is not None:
                continue
            if point_id and record.point_id == point_id:
                continue
            if price == record.price_at_prediction:
                continue

            actual_direction = "up" if price > record.price_at_prediction else "down"
            record.resolved_at = _utc_now()
            record.price_at_resolution = price
            record.actual_direction = actual_direction
            record.correct = actual_direction == record.direction
            resolved.append(asdict(record))

        return resolved

    def summary(self, source: str, coin_id: str) -> dict[str, Any]:
        normalized_source = source.strip().lower()
        normalized_coin = coin_id.strip().lower()
        records = [
            record
            for record in self._records
            if record.source == normalized_source and record.coin == normalized_coin
        ]
        resolved = [record for record in records if record.correct is not None]
        correct = [record for record in resolved if record.correct]
        accuracy = len(correct) / len(resolved) if resolved else 0.0

        return {
            "source": normalized_source,
            "total": len(records),
            "resolved": len(resolved),
            "pending": len(records) - len(resolved),
            "correct": len(correct),
            "accuracy": round(accuracy, 4),
        }

    def recent(self, coin_id: str, limit: int = 8) -> list[dict[str, Any]]:
        normalized_coin = coin_id.strip().lower()
        records = [record for record in self._records if record.coin == normalized_coin]
        return [asdict(record) for record in records[-limit:]][::-1]

    def scoreboard(self, coin_id: str) -> dict[str, Any]:
        normalized_coin = coin_id.strip().lower()
        return {
            "user": self.summary("user", normalized_coin),
            "classifier": self.summary("classifier", normalized_coin),
            "recent": self.recent(normalized_coin),
        }


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
