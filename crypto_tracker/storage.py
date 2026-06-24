from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Iterator
from typing import Any


SCHEMA_VERSION = 7
DEFAULT_PROFILE_ID = 1


def last_insert_row_id(cursor: sqlite3.Cursor) -> int:
    row_id = cursor.lastrowid
    if row_id is None:
        raise RuntimeError("SQLite did not report a last inserted row id.")
    return row_id


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class CryptoTrackerStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            current_version = connection.execute("PRAGMA user_version").fetchone()[0]
            if current_version < 1:
                self._apply_schema_v1(connection)
                connection.execute("PRAGMA user_version = 1")
                current_version = 1
            if current_version < 2:
                self._apply_schema_v2(connection)
                connection.execute("PRAGMA user_version = 2")
                current_version = 2
            if current_version < 3:
                self._apply_schema_v3(connection)
                connection.execute("PRAGMA user_version = 3")
                current_version = 3
            if current_version < 4:
                self._apply_schema_v4(connection)
                connection.execute("PRAGMA user_version = 4")
                current_version = 4
            if current_version < 5:
                self._apply_schema_v5(connection)
                connection.execute("PRAGMA user_version = 5")
                current_version = 5
            if current_version < 6:
                self._apply_schema_v6(connection)
                connection.execute("PRAGMA user_version = 6")
                current_version = 6
            if current_version < 7:
                self._apply_schema_v7(connection)
                connection.execute("PRAGMA user_version = 7")

    def _apply_schema_v1(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS coins (
                id TEXT PRIMARY KEY,
                symbol TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'manual',
                last_synced_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS price_points (
                coin_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                price_usd REAL NOT NULL CHECK (price_usd > 0),
                change_24h REAL,
                source TEXT NOT NULL DEFAULT 'live',
                created_at TEXT NOT NULL,
                PRIMARY KEY (coin_id, timestamp),
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_price_points_coin_timestamp
                ON price_points (coin_id, timestamp);

            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coin_id TEXT NOT NULL,
                model TEXT NOT NULL,
                status TEXT NOT NULL,
                point_id TEXT,
                input_price_usd REAL,
                predicted_price_usd REAL,
                predicted_change_percent REAL,
                direction TEXT,
                confidence REAL,
                score REAL,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                price_at_resolution REAL,
                actual_direction TEXT,
                correct INTEGER,
                absolute_error REAL,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE,
                UNIQUE (model, coin_id, point_id)
            );

            CREATE INDEX IF NOT EXISTS idx_predictions_coin_model_created
                ON predictions (coin_id, model, created_at);

            CREATE INDEX IF NOT EXISTS idx_predictions_pending
                ON predictions (coin_id, resolved_at);

            CREATE TABLE IF NOT EXISTS guesses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                coin_id TEXT NOT NULL,
                direction TEXT NOT NULL CHECK (direction IN ('up', 'down')),
                price_at_prediction REAL NOT NULL,
                point_id TEXT,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                price_at_resolution REAL,
                actual_direction TEXT,
                correct INTEGER,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE,
                UNIQUE (source, coin_id, point_id)
            );

            CREATE INDEX IF NOT EXISTS idx_guesses_coin_source_created
                ON guesses (coin_id, source, created_at);

            CREATE TABLE IF NOT EXISTS game_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coin_id TEXT NOT NULL,
                started_at TEXT NOT NULL,
                stopped_at TEXT,
                strategy TEXT NOT NULL DEFAULT 'classifier',
                starting_cash REAL NOT NULL,
                starting_coins REAL NOT NULL,
                user_final_value REAL,
                model_final_value REAL,
                user_profit_loss REAL,
                model_profit_loss REAL,
                status TEXT NOT NULL,
                snapshot_json TEXT,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_game_sessions_coin_started
                ON game_sessions (coin_id, started_at);
            """
        )

    def _apply_schema_v2(self, connection: sqlite3.Connection) -> None:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(game_sessions)").fetchall()
        }
        if "strategy" not in columns:
            connection.execute("ALTER TABLE game_sessions ADD COLUMN strategy TEXT NOT NULL DEFAULT 'classifier'")

    def _apply_schema_v3(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS watchlist (
                coin_id TEXT PRIMARY KEY,
                added_at TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_watchlist_sort_order
                ON watchlist (sort_order, added_at);
            """
        )

    def _apply_schema_v4(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS alert_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coin_id TEXT NOT NULL,
                rule_type TEXT NOT NULL CHECK (rule_type IN ('above', 'below', 'percent_change', 'classifier_flip')),
                threshold REAL,
                enabled INTEGER NOT NULL DEFAULT 1,
                last_triggered_key TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_alert_rules_coin_enabled
                ON alert_rules (coin_id, enabled);

            CREATE TABLE IF NOT EXISTS alert_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER NOT NULL,
                coin_id TEXT NOT NULL,
                rule_type TEXT NOT NULL,
                message TEXT NOT NULL,
                trigger_key TEXT NOT NULL,
                price_usd REAL,
                created_at TEXT NOT NULL,
                acknowledged_at TEXT,
                FOREIGN KEY (rule_id) REFERENCES alert_rules(id) ON DELETE CASCADE,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE,
                UNIQUE (rule_id, trigger_key)
            );

            CREATE INDEX IF NOT EXISTS idx_alert_events_coin_created
                ON alert_events (coin_id, created_at);
            """
        )

    def _apply_schema_v5(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                display_name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                last_selected_at TEXT
            );

            INSERT OR IGNORE INTO profiles (id, display_name, created_at, last_selected_at)
            VALUES (1, 'Local User', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);

            CREATE TABLE IF NOT EXISTS profile_settings (
                profile_id INTEGER NOT NULL,
                setting_key TEXT NOT NULL,
                setting_value TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (profile_id, setting_key),
                FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
            );
            """
        )
        for table_name in ("guesses", "game_sessions"):
            columns = {
                row["name"]
                for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
            }
            if "profile_id" not in columns:
                connection.execute(
                    f"ALTER TABLE {table_name} ADD COLUMN profile_id INTEGER NOT NULL DEFAULT {DEFAULT_PROFILE_ID}"
                )
        connection.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_guesses_profile_coin_created
                ON guesses (profile_id, coin_id, created_at);

            CREATE INDEX IF NOT EXISTS idx_game_sessions_profile_coin_started
                ON game_sessions (profile_id, coin_id, started_at);
            """
        )

    def _apply_schema_v6(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS holdings (
                profile_id INTEGER NOT NULL,
                coin_id TEXT NOT NULL,
                quantity REAL NOT NULL CHECK (quantity >= 0),
                average_cost_usd REAL NOT NULL CHECK (average_cost_usd >= 0),
                updated_at TEXT NOT NULL,
                PRIMARY KEY (profile_id, coin_id),
                FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_holdings_profile_updated
                ON holdings (profile_id, updated_at);

            CREATE TABLE IF NOT EXISTS portfolio_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                coin_id TEXT NOT NULL,
                transaction_type TEXT NOT NULL CHECK (transaction_type IN ('manual_set')),
                quantity_delta REAL NOT NULL,
                quantity_after REAL NOT NULL CHECK (quantity_after >= 0),
                price_usd REAL NOT NULL CHECK (price_usd >= 0),
                gross_value_usd REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_portfolio_transactions_profile_created
                ON portfolio_transactions (profile_id, created_at);

            CREATE INDEX IF NOT EXISTS idx_portfolio_transactions_coin_created
                ON portfolio_transactions (coin_id, created_at);
            """
        )

    def _apply_schema_v7(self, connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS briefings (
                coin_id TEXT NOT NULL,
                range_name TEXT NOT NULL,
                latest_point_id TEXT,
                generated_at TEXT NOT NULL,
                briefing_json TEXT NOT NULL,
                PRIMARY KEY (coin_id, range_name),
                FOREIGN KEY (coin_id) REFERENCES coins(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_briefings_coin_generated
                ON briefings (coin_id, generated_at);
            """
        )

    def upsert_coin(self, coin_id: str, symbol: str = "", name: str | None = None, source: str = "manual") -> None:
        normalized_coin_id = coin_id.strip().lower()
        now = utc_now_iso()
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO coins (id, symbol, name, source, last_synced_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    symbol = excluded.symbol,
                    name = excluded.name,
                    source = excluded.source,
                    last_synced_at = excluded.last_synced_at
                """,
                (normalized_coin_id, symbol.strip().upper(), name or normalized_coin_id, source, now),
            )

    def upsert_coins(self, coins: list[dict[str, Any]], source: str = "coingecko") -> int:
        now = utc_now_iso()
        rows = [
            (
                str(coin["id"]).strip().lower(),
                str(coin.get("symbol", "")).strip().upper(),
                str(coin.get("name") or coin["id"]).strip(),
                source,
                now,
            )
            for coin in coins
            if coin.get("id")
        ]
        if not rows:
            return 0
        with self._connection() as connection:
            connection.executemany(
                """
                INSERT INTO coins (id, symbol, name, source, last_synced_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    symbol = excluded.symbol,
                    name = excluded.name,
                    source = excluded.source,
                    last_synced_at = excluded.last_synced_at
                """,
                rows,
            )
        return len(rows)

    def search_coins(self, query: str = "", limit: int = 20) -> list[dict[str, Any]]:
        normalized_query = query.strip().lower()
        params: tuple[Any, ...]
        where_clause = ""
        if normalized_query:
            where_clause = "WHERE lower(id) LIKE ? OR lower(name) LIKE ? OR lower(symbol) LIKE ?"
            needle = f"%{normalized_query}%"
            params = (needle, needle, needle, normalized_query, normalized_query, f"{normalized_query}%", limit)
        else:
            params = (limit,)
        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT id, symbol, name, source, last_synced_at
                FROM coins
                {where_clause}
                ORDER BY
                    CASE
                        WHEN lower(id) = ? THEN 0
                        WHEN lower(symbol) = ? THEN 1
                        WHEN lower(name) LIKE ? THEN 2
                        ELSE 3
                    END,
                    name COLLATE NOCASE
                LIMIT ?
                """
                if normalized_query
                else """
                SELECT id, symbol, name, source, last_synced_at
                FROM coins
                ORDER BY name COLLATE NOCASE
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def create_profile(self, display_name: str) -> int:
        name = display_name.strip()
        if not name:
            raise ValueError("Profile name is required.")
        if len(name) > 40:
            raise ValueError("Profile name must be 40 characters or fewer.")
        existing = [
            profile
            for profile in self.list_profiles()
            if profile["display_name"].strip().lower() == name.lower()
        ]
        if existing:
            return int(existing[0]["id"])
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO profiles (display_name, created_at, last_selected_at)
                VALUES (?, ?, ?)
                """,
                (name, utc_now_iso(), utc_now_iso()),
            )
            return last_insert_row_id(cursor)

    def list_profiles(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, display_name, created_at, last_selected_at
                FROM profiles
                ORDER BY id ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def resolve_profile_id(self, profile_id: int | str | None = None) -> int:
        try:
            parsed_profile_id = int(profile_id) if profile_id is not None else DEFAULT_PROFILE_ID
        except (TypeError, ValueError):
            parsed_profile_id = DEFAULT_PROFILE_ID
        with self._connection() as connection:
            row = connection.execute("SELECT id FROM profiles WHERE id = ?", (parsed_profile_id,)).fetchone()
            if row is None:
                row = connection.execute("SELECT id FROM profiles WHERE id = ?", (DEFAULT_PROFILE_ID,)).fetchone()
            profile_id_value = int(row["id"]) if row else DEFAULT_PROFILE_ID
            connection.execute(
                "UPDATE profiles SET last_selected_at = ? WHERE id = ?",
                (utc_now_iso(), profile_id_value),
            )
        return profile_id_value

    def save_profile_setting(self, profile_id: int, key: str, value: str) -> None:
        normalized_key = key.strip().lower()
        if not normalized_key:
            raise ValueError("Setting key is required.")
        resolved_profile_id = self.resolve_profile_id(profile_id)
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO profile_settings (profile_id, setting_key, setting_value, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(profile_id, setting_key) DO UPDATE SET
                    setting_value = excluded.setting_value,
                    updated_at = excluded.updated_at
                """,
                (resolved_profile_id, normalized_key, value, utc_now_iso()),
            )

    def profile_settings(self, profile_id: int) -> dict[str, str]:
        resolved_profile_id = self.resolve_profile_id(profile_id)
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT setting_key, setting_value
                FROM profile_settings
                WHERE profile_id = ?
                """,
                (resolved_profile_id,),
            ).fetchall()
        return {row["setting_key"]: row["setting_value"] for row in rows}

    def set_portfolio_holding(
        self,
        profile_id: int | str | None,
        coin_id: str,
        quantity: float,
        average_cost_usd: float,
    ) -> None:
        normalized_coin_id = coin_id.strip().lower()
        if not normalized_coin_id:
            raise ValueError("Coin is required.")
        normalized_quantity = float(quantity)
        normalized_average_cost = float(average_cost_usd)
        if normalized_quantity < 0:
            raise ValueError("Quantity cannot be negative.")
        if normalized_average_cost < 0:
            raise ValueError("Average cost cannot be negative.")

        resolved_profile_id = self.resolve_profile_id(profile_id)
        self.upsert_coin(normalized_coin_id, name=normalized_coin_id, source="portfolio")
        now = utc_now_iso()
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT quantity
                FROM holdings
                WHERE profile_id = ? AND coin_id = ?
                """,
                (resolved_profile_id, normalized_coin_id),
            ).fetchone()
            previous_quantity = float(row["quantity"]) if row else 0.0

            if normalized_quantity == 0:
                connection.execute(
                    """
                    DELETE FROM holdings
                    WHERE profile_id = ? AND coin_id = ?
                    """,
                    (resolved_profile_id, normalized_coin_id),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO holdings (profile_id, coin_id, quantity, average_cost_usd, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, coin_id) DO UPDATE SET
                        quantity = excluded.quantity,
                        average_cost_usd = excluded.average_cost_usd,
                        updated_at = excluded.updated_at
                    """,
                    (resolved_profile_id, normalized_coin_id, normalized_quantity, normalized_average_cost, now),
                )

            quantity_delta = normalized_quantity - previous_quantity
            connection.execute(
                """
                INSERT INTO portfolio_transactions (
                    profile_id, coin_id, transaction_type, quantity_delta, quantity_after,
                    price_usd, gross_value_usd, created_at
                )
                VALUES (?, ?, 'manual_set', ?, ?, ?, ?, ?)
                """,
                (
                    resolved_profile_id,
                    normalized_coin_id,
                    quantity_delta,
                    normalized_quantity,
                    normalized_average_cost,
                    quantity_delta * normalized_average_cost,
                    now,
                ),
            )

    def list_portfolio_holdings(self, profile_id: int | str | None = None) -> list[dict[str, Any]]:
        resolved_profile_id = self.resolve_profile_id(profile_id)
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    h.profile_id,
                    h.coin_id AS coin,
                    COALESCE(c.symbol, '') AS symbol,
                    COALESCE(c.name, h.coin_id) AS name,
                    h.quantity,
                    h.average_cost_usd,
                    h.updated_at
                FROM holdings h
                LEFT JOIN coins c ON c.id = h.coin_id
                WHERE h.profile_id = ?
                ORDER BY h.updated_at DESC, h.coin_id ASC
                """,
                (resolved_profile_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_portfolio_transactions(
        self,
        profile_id: int | str | None = None,
        limit: int = 8,
    ) -> list[dict[str, Any]]:
        resolved_profile_id = self.resolve_profile_id(profile_id)
        safe_limit = max(1, min(int(limit), 50))
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    t.id,
                    t.profile_id,
                    t.coin_id AS coin,
                    COALESCE(c.symbol, '') AS symbol,
                    COALESCE(c.name, t.coin_id) AS name,
                    t.transaction_type,
                    t.quantity_delta,
                    t.quantity_after,
                    t.price_usd,
                    t.gross_value_usd,
                    t.created_at
                FROM portfolio_transactions t
                LEFT JOIN coins c ON c.id = t.coin_id
                WHERE t.profile_id = ?
                ORDER BY t.created_at DESC, t.id DESC
                LIMIT ?
                """,
                (resolved_profile_id, safe_limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_watchlist_coin(self, coin_id: str) -> None:
        normalized_coin_id = coin_id.strip().lower()
        if not normalized_coin_id:
            raise ValueError("Coin is required.")
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO coins (id, symbol, name, source, last_synced_at)
                VALUES (?, '', ?, 'watchlist', ?)
                ON CONFLICT(id) DO NOTHING
                """,
                (normalized_coin_id, normalized_coin_id, utc_now_iso()),
            )
            next_sort_order = int(
                connection.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 FROM watchlist").fetchone()[0]
            )
            connection.execute(
                """
                INSERT INTO watchlist (coin_id, added_at, sort_order)
                VALUES (?, ?, ?)
                ON CONFLICT(coin_id) DO NOTHING
                """,
                (normalized_coin_id, utc_now_iso(), next_sort_order),
            )

    def remove_watchlist_coin(self, coin_id: str) -> bool:
        normalized_coin_id = coin_id.strip().lower()
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM watchlist WHERE coin_id = ?", (normalized_coin_id,))
            return cursor.rowcount > 0

    def list_watchlist(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    w.coin_id AS id,
                    COALESCE(c.symbol, '') AS symbol,
                    COALESCE(c.name, w.coin_id) AS name,
                    w.added_at,
                    w.sort_order
                FROM watchlist w
                LEFT JOIN coins c ON c.id = w.coin_id
                ORDER BY w.sort_order ASC, w.added_at ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def create_alert_rule(self, coin_id: str, rule_type: str, threshold: float | None = None) -> int:
        normalized_coin_id = coin_id.strip().lower()
        if not normalized_coin_id:
            raise ValueError("Coin is required.")
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO coins (id, symbol, name, source, last_synced_at)
                VALUES (?, '', ?, 'alert', ?)
                ON CONFLICT(id) DO NOTHING
                """,
                (normalized_coin_id, normalized_coin_id, utc_now_iso()),
            )
            cursor = connection.execute(
                """
                INSERT INTO alert_rules (coin_id, rule_type, threshold, enabled, created_at)
                VALUES (?, ?, ?, 1, ?)
                """,
                (normalized_coin_id, rule_type, threshold, utc_now_iso()),
            )
            return last_insert_row_id(cursor)

    def list_alert_rules(self, coin_id: str | None = None, enabled_only: bool = False) -> list[dict[str, Any]]:
        params: list[Any] = []
        where_parts: list[str] = []
        if coin_id:
            where_parts.append("coin_id = ?")
            params.append(coin_id.strip().lower())
        if enabled_only:
            where_parts.append("enabled = 1")
        where_clause = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""
        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT id, coin_id, rule_type, threshold, enabled, last_triggered_key, created_at
                FROM alert_rules
                {where_clause}
                ORDER BY created_at DESC, id DESC
                """,
                params,
            ).fetchall()
        return [self._alert_rule_row_to_dict(row) for row in rows]

    def delete_alert_rule(self, rule_id: int) -> bool:
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM alert_rules WHERE id = ?", (int(rule_id),))
            return cursor.rowcount > 0

    def record_alert_event(
        self,
        rule_id: int,
        coin_id: str,
        rule_type: str,
        message: str,
        trigger_key: str,
        price_usd: float | None,
    ) -> bool:
        normalized_coin_id = coin_id.strip().lower()
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO alert_events (
                    rule_id, coin_id, rule_type, message, trigger_key, price_usd, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (int(rule_id), normalized_coin_id, rule_type, message, trigger_key, price_usd, utc_now_iso()),
            )
            inserted = cursor.rowcount > 0
            if inserted:
                connection.execute(
                    "UPDATE alert_rules SET last_triggered_key = ? WHERE id = ?",
                    (trigger_key, int(rule_id)),
                )
            return inserted

    def list_alert_events(
        self,
        coin_id: str | None = None,
        limit: int = 12,
        include_acknowledged: bool = False,
    ) -> list[dict[str, Any]]:
        params: list[Any] = []
        where_parts: list[str] = []
        if coin_id:
            where_parts.append("coin_id = ?")
            params.append(coin_id.strip().lower())
        if not include_acknowledged:
            where_parts.append("acknowledged_at IS NULL")
        where_clause = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""
        params.append(max(1, min(int(limit), 50)))
        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT id, rule_id, coin_id, rule_type, message, trigger_key, price_usd, created_at, acknowledged_at
                FROM alert_events
                {where_clause}
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def acknowledge_alert_events(self, coin_id: str | None = None) -> int:
        params: list[Any] = [utc_now_iso()]
        where_clause = "WHERE acknowledged_at IS NULL"
        if coin_id:
            where_clause += " AND coin_id = ?"
            params.append(coin_id.strip().lower())
        with self._connection() as connection:
            cursor = connection.execute(
                f"""
                UPDATE alert_events
                SET acknowledged_at = ?
                {where_clause}
                """,
                params,
            )
            return cursor.rowcount

    def latest_prediction_direction(
        self,
        coin_id: str,
        model: str,
        exclude_point_id: str | None = None,
    ) -> str | None:
        params: list[Any] = [coin_id.strip().lower(), model]
        where_clause = "WHERE coin_id = ? AND model = ? AND direction IS NOT NULL"
        if exclude_point_id is not None:
            where_clause += " AND (point_id IS NULL OR point_id != ?)"
            params.append(exclude_point_id)
        with self._connection() as connection:
            row = connection.execute(
                f"""
                SELECT direction
                FROM predictions
                {where_clause}
                ORDER BY created_at DESC, id DESC
                LIMIT 1
                """,
                params,
            ).fetchone()
        return str(row["direction"]) if row else None

    def save_price_point(self, point: dict[str, Any], source: str = "live") -> None:
        coin_id = str(point["coin"]).strip().lower()
        timestamp = str(point.get("timestamp") or point.get("fetched_at") or utc_now_iso())
        price_usd = float(point["price_usd"])
        change_24h = point.get("change_24h")
        self.upsert_coin(coin_id, name=coin_id, source="observed")
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO price_points (coin_id, timestamp, price_usd, change_24h, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(coin_id, timestamp) DO UPDATE SET
                    price_usd = excluded.price_usd,
                    change_24h = COALESCE(excluded.change_24h, price_points.change_24h),
                    source = excluded.source
                """,
                (coin_id, timestamp, price_usd, change_24h, source, utc_now_iso()),
            )

    def save_price_points(self, points: list[dict[str, Any]], source: str = "historical") -> int:
        for point in points:
            self.save_price_point(point, source=source)
        return len(points)

    def get_price_history(
        self,
        coin_id: str,
        since: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        normalized_coin_id = coin_id.strip().lower()
        params: list[Any] = [normalized_coin_id]
        where_clause = "WHERE coin_id = ?"
        if since:
            where_clause += " AND timestamp >= ?"
            params.append(since)
        query = f"""
            SELECT coin_id AS coin, timestamp AS fetched_at, price_usd, change_24h, source
            FROM price_points
            {where_clause}
            ORDER BY timestamp ASC
        """
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)
        with self._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def latest_price(self, coin_id: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT coin_id AS coin, timestamp AS fetched_at, price_usd, change_24h, source
                FROM price_points
                WHERE coin_id = ?
                ORDER BY timestamp DESC
                LIMIT 1
                """,
                (coin_id.strip().lower(),),
            ).fetchone()
        return dict(row) if row else None

    def export_rows(
        self,
        dataset: str,
        coin_id: str | None = None,
        limit: int = 5000,
        profile_id: int | str | None = None,
    ) -> list[dict[str, Any]]:
        normalized_dataset = dataset.strip().lower()
        normalized_coin_id = coin_id.strip().lower() if coin_id else None
        resolved_profile_id = self.resolve_profile_id(profile_id) if profile_id is not None else None
        safe_limit = max(1, min(int(limit), 50000))
        queries = {
            "prices": """
                SELECT coin_id AS coin, timestamp, price_usd, change_24h, source, created_at
                FROM price_points
                {where_clause}
                ORDER BY timestamp DESC
                LIMIT ?
            """,
            "guesses": """
                SELECT profile_id, source, coin_id AS coin, direction, price_at_prediction, point_id,
                    created_at, resolved_at, price_at_resolution, actual_direction, correct
                FROM guesses
                {where_clause}
                ORDER BY created_at DESC
                LIMIT ?
            """,
            "predictions": """
                SELECT coin_id AS coin, model, status, point_id, input_price_usd,
                    predicted_price_usd, predicted_change_percent, direction, confidence,
                    score, created_at, resolved_at, price_at_resolution, actual_direction,
                    correct, absolute_error
                FROM predictions
                {where_clause}
                ORDER BY created_at DESC
                LIMIT ?
            """,
            "game_sessions": """
                SELECT profile_id, coin_id AS coin, started_at, stopped_at, strategy, starting_cash,
                    starting_coins, user_final_value, model_final_value, user_profit_loss,
                    model_profit_loss, status
                FROM game_sessions
                {where_clause}
                ORDER BY started_at DESC
                LIMIT ?
            """,
        }
        if normalized_dataset not in queries:
            raise ValueError("Unsupported export dataset.")

        where_parts: list[str] = []
        params: list[Any] = []
        if normalized_coin_id:
            where_parts.append("coin_id = ?")
            params.append(normalized_coin_id)
        if normalized_dataset in {"guesses", "game_sessions"} and resolved_profile_id is not None:
            where_parts.append("profile_id = ?")
            params.append(resolved_profile_id)
        where_clause = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""
        params.append(safe_limit)
        query = queries[normalized_dataset].format(where_clause=where_clause)
        with self._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def record_prediction(
        self,
        coin_id: str,
        model: str,
        status: str,
        point_id: str | None,
        input_price_usd: float | None,
        prediction: dict[str, Any],
    ) -> None:
        normalized_coin_id = coin_id.strip().lower()
        self.upsert_coin(normalized_coin_id, name=normalized_coin_id, source="observed")
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO predictions (
                    coin_id, model, status, point_id, input_price_usd, predicted_price_usd,
                    predicted_change_percent, direction, confidence, score, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(model, coin_id, point_id) DO UPDATE SET
                    status = excluded.status,
                    input_price_usd = excluded.input_price_usd,
                    predicted_price_usd = excluded.predicted_price_usd,
                    predicted_change_percent = excluded.predicted_change_percent,
                    direction = excluded.direction,
                    confidence = excluded.confidence,
                    score = excluded.score
                """,
                (
                    normalized_coin_id,
                    model,
                    status,
                    point_id,
                    input_price_usd,
                    prediction.get("predicted_price_usd"),
                    prediction.get("predicted_change_percent"),
                    prediction.get("direction"),
                    prediction.get("confidence"),
                    prediction.get("score"),
                    utc_now_iso(),
                ),
            )

    def resolve_pending_predictions(self, coin_id: str, current_price: float, point_id: str | None = None) -> int:
        normalized_coin_id = coin_id.strip().lower()
        price = float(current_price)
        resolved_count = 0
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM predictions
                WHERE coin_id = ?
                  AND status = 'ready'
                  AND resolved_at IS NULL
                  AND input_price_usd IS NOT NULL
                  AND (point_id IS NULL OR point_id != ?)
                """,
                (normalized_coin_id, point_id),
            ).fetchall()
            for row in rows:
                input_price = float(row["input_price_usd"])
                if input_price == price:
                    continue
                actual_direction = "up" if price > input_price else "down"
                expected_direction = row["direction"]
                if expected_direction is None and row["predicted_price_usd"] is not None:
                    expected_direction = "up" if float(row["predicted_price_usd"]) >= input_price else "down"
                correct = None if expected_direction is None else int(expected_direction == actual_direction)
                absolute_error = None
                if row["predicted_price_usd"] is not None:
                    absolute_error = abs(float(row["predicted_price_usd"]) - price)
                connection.execute(
                    """
                    UPDATE predictions
                    SET resolved_at = ?, price_at_resolution = ?, actual_direction = ?,
                        correct = ?, absolute_error = ?
                    WHERE id = ?
                    """,
                    (utc_now_iso(), price, actual_direction, correct, absolute_error, row["id"]),
                )
                resolved_count += 1
        return resolved_count

    def prediction_metrics(self, coin_id: str, since: str | None = None) -> dict[str, Any]:
        normalized_coin_id = coin_id.strip().lower()
        params: list[Any] = [normalized_coin_id]
        where_clause = "WHERE coin_id = ? AND status = 'ready'"
        if since:
            where_clause += " AND created_at >= ?"
            params.append(since)
        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT *
                FROM predictions
                {where_clause}
                ORDER BY created_at DESC
                """,
                params,
            ).fetchall()

        by_model: dict[str, list[sqlite3.Row]] = {}
        for row in rows:
            by_model.setdefault(row["model"], []).append(row)

        summaries: dict[str, dict[str, Any]] = {}
        for model, model_rows in by_model.items():
            resolved = [row for row in model_rows if row["resolved_at"] is not None]
            correct = [row for row in resolved if row["correct"] == 1]
            errors = [float(row["absolute_error"]) for row in resolved if row["absolute_error"] is not None]
            confidences = [float(row["confidence"]) for row in model_rows if row["confidence"] is not None]
            summaries[model] = {
                "model": model,
                "total": len(model_rows),
                "resolved": len(resolved),
                "pending": len(model_rows) - len(resolved),
                "correct": len(correct),
                "accuracy": round(len(correct) / len(resolved), 4) if resolved else None,
                "mean_absolute_error": round(sum(errors) / len(errors), 6) if errors else None,
                "average_confidence": round(sum(confidences) / len(confidences), 4) if confidences else None,
            }

        return {
            "models": summaries,
            "recent": [self._prediction_row_to_dict(row) for row in rows[:12]],
        }

    def list_chart_predictions(self, coin_id: str, since: str | None = None, limit: int = 12) -> list[dict[str, Any]]:
        normalized_coin_id = coin_id.strip().lower()
        params: list[Any] = [normalized_coin_id]
        where_clause = "WHERE coin_id = ? AND status = 'ready' AND point_id IS NOT NULL"
        if since:
            where_clause += " AND point_id >= ?"
            params.append(since)
        params.append(max(1, min(int(limit), 50)))
        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT coin_id AS coin, model, status, point_id, input_price_usd,
                    predicted_price_usd, predicted_change_percent, direction, confidence,
                    score, created_at
                FROM predictions
                {where_clause}
                ORDER BY point_id DESC, id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    def get_cached_briefing(self, coin_id: str, range_name: str, latest_point_id: str | None) -> dict[str, Any] | None:
        normalized_coin_id = coin_id.strip().lower()
        normalized_range = range_name.strip().lower()
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT latest_point_id, briefing_json
                FROM briefings
                WHERE coin_id = ? AND range_name = ?
                """,
                (normalized_coin_id, normalized_range),
            ).fetchone()
        if not row or row["latest_point_id"] != latest_point_id:
            return None
        return json.loads(str(row["briefing_json"]))

    def save_briefing(
        self,
        coin_id: str,
        range_name: str,
        briefing: dict[str, Any],
        latest_point_id: str | None,
    ) -> None:
        normalized_coin_id = coin_id.strip().lower()
        normalized_range = range_name.strip().lower()
        self.upsert_coin(normalized_coin_id, name=normalized_coin_id, source="observed")
        generated_at = str(briefing.get("generated_at") or utc_now_iso())
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO briefings (coin_id, range_name, latest_point_id, generated_at, briefing_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(coin_id, range_name) DO UPDATE SET
                    latest_point_id = excluded.latest_point_id,
                    generated_at = excluded.generated_at,
                    briefing_json = excluded.briefing_json
                """,
                (normalized_coin_id, normalized_range, latest_point_id, generated_at, json.dumps(briefing, sort_keys=True)),
            )

    def save_guess(
        self,
        source: str,
        coin_id: str,
        direction: str,
        price_at_prediction: float,
        point_id: str | None,
        profile_id: int | str | None = None,
    ) -> None:
        normalized_coin_id = coin_id.strip().lower()
        resolved_profile_id = self.resolve_profile_id(profile_id)
        self.upsert_coin(normalized_coin_id, name=normalized_coin_id, source="observed")
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO guesses (profile_id, source, coin_id, direction, price_at_prediction, point_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source, coin_id, point_id) DO NOTHING
                """,
                (
                    resolved_profile_id,
                    source.strip().lower(),
                    normalized_coin_id,
                    direction.strip().lower(),
                    float(price_at_prediction),
                    point_id,
                    utc_now_iso(),
                ),
            )

    def resolve_pending_guesses(self, coin_id: str, current_price: float, point_id: str | None = None) -> int:
        normalized_coin_id = coin_id.strip().lower()
        price = float(current_price)
        resolved_count = 0
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM guesses
                WHERE coin_id = ?
                  AND resolved_at IS NULL
                  AND (point_id IS NULL OR point_id != ?)
                """,
                (normalized_coin_id, point_id),
            ).fetchall()
            for row in rows:
                prediction_price = float(row["price_at_prediction"])
                if price == prediction_price:
                    continue
                actual_direction = "up" if price > prediction_price else "down"
                connection.execute(
                    """
                    UPDATE guesses
                    SET resolved_at = ?, price_at_resolution = ?, actual_direction = ?, correct = ?
                    WHERE id = ?
                    """,
                    (utc_now_iso(), price, actual_direction, int(actual_direction == row["direction"]), row["id"]),
                )
                resolved_count += 1
        return resolved_count

    def guess_scoreboard(self, coin_id: str, limit: int = 8, profile_id: int | str | None = None) -> dict[str, Any]:
        normalized_coin_id = coin_id.strip().lower()
        resolved_profile_id = self.resolve_profile_id(profile_id)
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM guesses
                WHERE coin_id = ? AND profile_id = ?
                ORDER BY created_at DESC
                """,
                (normalized_coin_id, resolved_profile_id),
            ).fetchall()

        def summary(source: str) -> dict[str, Any]:
            source_rows = [row for row in rows if row["source"] == source]
            resolved = [row for row in source_rows if row["correct"] is not None]
            correct = [row for row in resolved if row["correct"] == 1]
            return {
                "source": source,
                "total": len(source_rows),
                "resolved": len(resolved),
                "pending": len(source_rows) - len(resolved),
                "correct": len(correct),
                "accuracy": round(len(correct) / len(resolved), 4) if resolved else 0.0,
            }

        return {
            "user": summary("user"),
            "classifier": summary("classifier"),
            "recent": [self._guess_row_to_dict(row) for row in rows[:limit]],
        }

    def create_game_session(
        self,
        coin_id: str,
        starting_cash: float,
        starting_coins: float,
        snapshot: dict[str, Any],
        strategy: str = "classifier",
        profile_id: int | str | None = None,
    ) -> int:
        normalized_coin_id = coin_id.strip().lower()
        resolved_profile_id = self.resolve_profile_id(profile_id)
        self.upsert_coin(normalized_coin_id, name=normalized_coin_id, source="observed")
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO game_sessions (
                    profile_id, coin_id, started_at, strategy, starting_cash, starting_coins, status, snapshot_json
                )
                VALUES (?, ?, ?, ?, ?, ?, 'active', ?)
                """,
                (
                    resolved_profile_id,
                    normalized_coin_id,
                    utc_now_iso(),
                    strategy,
                    float(starting_cash),
                    float(starting_coins),
                    json.dumps(snapshot),
                ),
            )
            return last_insert_row_id(cursor)

    def complete_game_session(self, session_id: int, snapshot: dict[str, Any]) -> None:
        user = snapshot.get("user", {})
        model = snapshot.get("model", {})
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE game_sessions
                SET stopped_at = ?, status = 'completed', user_final_value = ?,
                    model_final_value = ?, user_profit_loss = ?, model_profit_loss = ?,
                    snapshot_json = ?
                WHERE id = ?
                """,
                (
                    utc_now_iso(),
                    user.get("value"),
                    model.get("value"),
                    user.get("profit_loss"),
                    model.get("profit_loss"),
                    json.dumps(snapshot),
                    session_id,
                ),
            )

    def game_session_count(self) -> int:
        with self._connection() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM game_sessions").fetchone()[0])

    def latest_game_session(self) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM game_sessions
                ORDER BY id DESC
                LIMIT 1
                """
            ).fetchone()
        return dict(row) if row else None

    def _prediction_row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "coin": row["coin_id"],
            "model": row["model"],
            "status": row["status"],
            "direction": row["direction"],
            "confidence": row["confidence"],
            "predicted_price_usd": row["predicted_price_usd"],
            "predicted_change_percent": row["predicted_change_percent"],
            "created_at": row["created_at"],
            "resolved_at": row["resolved_at"],
            "actual_direction": row["actual_direction"],
            "correct": None if row["correct"] is None else bool(row["correct"]),
            "absolute_error": row["absolute_error"],
        }

    def _guess_row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "source": row["source"],
            "coin": row["coin_id"],
            "direction": row["direction"],
            "created_at": row["created_at"],
            "resolved_at": row["resolved_at"],
            "actual_direction": row["actual_direction"],
            "correct": None if row["correct"] is None else bool(row["correct"]),
        }

    def _alert_rule_row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "coin": row["coin_id"],
            "type": row["rule_type"],
            "threshold": row["threshold"],
            "enabled": bool(row["enabled"]),
            "last_triggered_key": row["last_triggered_key"],
            "created_at": row["created_at"],
        }
