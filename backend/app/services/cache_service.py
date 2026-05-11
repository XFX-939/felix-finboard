from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

from app.db.database import get_connection, get_db_path


def _now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _row_to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row else None


def _display_time(timestamp: str) -> str:
    if not timestamp:
        return ""
    if " " in timestamp:
        return timestamp.split(" ", 1)[1][:5]
    if "T" in timestamp:
        return timestamp.split("T", 1)[1][:5]
    return timestamp[:5]


class DuplicateWatchlistItem(Exception):
    pass


class CacheService:
    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else get_db_path()

    def upsert_quote(self, quote: dict) -> None:
        with get_connection(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO quote_cache (
                    symbol, name, market, latest_price, change_amount,
                    change_percent, volume, turnover, data_status, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol) DO UPDATE SET
                    name = excluded.name,
                    market = excluded.market,
                    latest_price = excluded.latest_price,
                    change_amount = excluded.change_amount,
                    change_percent = excluded.change_percent,
                    volume = excluded.volume,
                    turnover = excluded.turnover,
                    data_status = excluded.data_status,
                    updated_at = excluded.updated_at
                """,
                (
                    quote["symbol"],
                    quote.get("name"),
                    quote.get("market"),
                    quote.get("latest_price"),
                    quote.get("change_amount"),
                    quote.get("change_percent"),
                    quote.get("volume"),
                    quote.get("turnover"),
                    quote.get("data_status", "cache"),
                    quote.get("updated_at") or _now_text(),
                ),
            )
            connection.commit()

    def upsert_quotes(self, quotes: Iterable[dict]) -> None:
        for quote in quotes:
            self.upsert_quote(quote)

    def get_quote(self, symbol: str) -> dict | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM quote_cache WHERE symbol = ?",
                (symbol,),
            ).fetchone()
        return _row_to_dict(row)

    def get_quotes(self, symbols: Iterable[str]) -> list[dict]:
        symbols_list = list(symbols)
        if not symbols_list:
            return []
        placeholders = ",".join("?" for _ in symbols_list)
        with get_connection(self.db_path) as connection:
            rows = connection.execute(
                f"SELECT * FROM quote_cache WHERE symbol IN ({placeholders})",
                symbols_list,
            ).fetchall()
        quotes = [dict(row) for row in rows]
        order = {symbol: index for index, symbol in enumerate(symbols_list)}
        return sorted(quotes, key=lambda item: order.get(item["symbol"], 9999))

    def replace_intraday(self, symbol: str, points: list[dict]) -> None:
        with get_connection(self.db_path) as connection:
            connection.execute("DELETE FROM intraday_cache WHERE symbol = ?", (symbol,))
            connection.executemany(
                """
                INSERT INTO intraday_cache (symbol, timestamp, price, volume)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        symbol,
                        point.get("timestamp") or point.get("time"),
                        point.get("price"),
                        point.get("volume"),
                    )
                    for point in points
                    if point.get("price") is not None and (point.get("timestamp") or point.get("time"))
                ],
            )
            connection.commit()

    def get_intraday(self, symbol: str) -> list[dict]:
        with get_connection(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT timestamp, price, volume
                FROM intraday_cache
                WHERE symbol = ?
                ORDER BY timestamp ASC
                """,
                (symbol,),
            ).fetchall()
        return [
            {
                "time": _display_time(row["timestamp"]),
                "timestamp": row["timestamp"],
                "price": row["price"],
                "volume": row["volume"],
            }
            for row in rows
        ]

    def list_watchlist(self) -> list[dict]:
        with get_connection(self.db_path) as connection:
            rows = connection.execute(
                "SELECT * FROM watchlist ORDER BY created_at ASC, id ASC"
            ).fetchall()
        return [dict(row) for row in rows]

    def add_watchlist(self, stock: dict) -> dict:
        try:
            with get_connection(self.db_path) as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO watchlist (symbol, name, market)
                    VALUES (?, ?, ?)
                    """,
                    (stock["symbol"], stock["name"], stock.get("market")),
                )
                connection.commit()
                item_id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            raise DuplicateWatchlistItem(stock["symbol"]) from exc
        return {
            "id": item_id,
            "symbol": stock["symbol"],
            "name": stock["name"],
            "market": stock.get("market"),
            "created_at": _now_text(),
        }

    def remove_watchlist(self, symbol: str) -> bool:
        with get_connection(self.db_path) as connection:
            cursor = connection.execute("DELETE FROM watchlist WHERE symbol = ?", (symbol,))
            connection.commit()
        return cursor.rowcount > 0

    def latest_quote_update(self) -> str | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute("SELECT MAX(updated_at) AS updated_at FROM quote_cache").fetchone()
        return row["updated_at"] if row and row["updated_at"] else None

    def log_refresh(
        self,
        refresh_type: str,
        status: str,
        message: str,
        started_at: str,
        finished_at: str | None = None,
    ) -> None:
        with get_connection(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO refresh_log (
                    refresh_type, status, message, started_at, finished_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (refresh_type, status, message, started_at, finished_at or _now_text()),
            )
            connection.commit()
