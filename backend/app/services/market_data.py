from __future__ import annotations

import os
import threading
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

from app.db.database import get_db_path, init_database
from app.db.models import INDEX_DEFINITIONS, INDEX_SYMBOLS
from app.services.cache_service import CacheService, DuplicateWatchlistItem
from app.utils.logger import get_logger
from app.utils.trading_time import get_refresh_cadence, should_try_refresh


logger = get_logger(__name__)


class MarketDataError(Exception):
    pass


class ProviderUnavailable(MarketDataError):
    pass


class StockNotFound(MarketDataError):
    pass


class StockAlreadyExists(MarketDataError):
    pass


class MarketDataProvider(ABC):
    source_name = "unknown"

    @abstractmethod
    def get_indices_quotes(self) -> list[dict]:
        raise NotImplementedError

    @abstractmethod
    def get_index_intraday(self, symbol: str) -> list[dict]:
        raise NotImplementedError

    @abstractmethod
    def search_stock(self, query: str) -> dict | None:
        raise NotImplementedError

    @abstractmethod
    def get_stock_quote(self, symbol: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def get_stock_intraday(self, symbol: str) -> list[dict]:
        raise NotImplementedError

    def healthcheck(self) -> bool:
        try:
            self.get_indices_quotes()
            return True
        except Exception:
            return False


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def quote_with_intraday(quote: dict, intraday: list[dict]) -> dict:
    return {
        "symbol": quote.get("symbol"),
        "name": quote.get("name"),
        "market": quote.get("market"),
        "latest_price": quote.get("latest_price"),
        "change_amount": quote.get("change_amount"),
        "change_percent": quote.get("change_percent"),
        "volume": quote.get("volume"),
        "turnover": quote.get("turnover"),
        "updated_at": quote.get("updated_at"),
        "data_status": quote.get("data_status", "cache"),
        "intraday": intraday,
    }


class MarketDataService:
    def __init__(self, cache: CacheService, provider: MarketDataProvider) -> None:
        self.cache = cache
        self.provider = provider
        self._refresh_lock = threading.Lock()

    def get_indices_payload(self, background_refresh=None) -> dict:
        latest = self.cache.latest_quote_update()
        cached_indices = self._cached_indices()
        if cached_indices and should_try_refresh(latest):
            self._schedule_or_run(background_refresh, self.refresh_indices)

        if not cached_indices:
            try:
                self.refresh_indices()
                cached_indices = self._cached_indices()
            except Exception as exc:
                logger.warning("index refresh failed before cache response: %s", exc)

        data_status = self._combined_status(cached_indices)
        return {
            "status": "ok" if cached_indices else "error",
            "source": self.provider.source_name if data_status == "realtime" else "cache",
            "updated_at": self.cache.latest_quote_update(),
            "data_status": data_status if cached_indices else "exception",
            "message": None
            if data_status == "realtime"
            else "行情源暂不可用，当前显示缓存数据" if cached_indices else "暂无行情缓存",
            "indices": cached_indices,
        }

    def get_watchlist_payload(self, background_refresh=None) -> dict:
        latest = self.cache.latest_quote_update()
        if should_try_refresh(latest):
            self._schedule_or_run(background_refresh, self.refresh_watchlist)

        items = self._cached_watchlist()
        data_status = self._combined_status(items)
        return {
            "status": "ok",
            "source": self.provider.source_name if data_status == "realtime" else "cache",
            "updated_at": self.cache.latest_quote_update(),
            "data_status": data_status,
            "message": None
            if data_status == "realtime"
            else "行情源暂不可用，当前显示缓存数据" if items else None,
            "watchlist": items,
        }

    def add_watchlist_item(self, query: str) -> dict:
        normalized_query = query.strip()
        if not normalized_query:
            raise StockNotFound("empty query")

        existing_items = self.cache.list_watchlist()
        if any(
            item["symbol"] == normalized_query or item["name"] == normalized_query
            for item in existing_items
        ):
            raise StockAlreadyExists(normalized_query)

        stock = self.provider.search_stock(normalized_query)
        if not stock:
            raise StockNotFound(normalized_query)

        if any(item["symbol"] == stock["symbol"] for item in existing_items):
            raise StockAlreadyExists(stock["symbol"])

        try:
            self.cache.add_watchlist(stock)
        except DuplicateWatchlistItem as exc:
            raise StockAlreadyExists(stock["symbol"]) from exc

        if not self.cache.get_quote(stock["symbol"]):
            self.cache.upsert_quote(
                {
                    **stock,
                    "latest_price": None,
                    "change_amount": None,
                    "change_percent": None,
                    "volume": None,
                    "turnover": None,
                    "data_status": "cache",
                    "updated_at": now_text(),
                }
            )
        threading.Thread(target=self.refresh_watchlist, daemon=True).start()

        quote = self.cache.get_quote(stock["symbol"]) or stock
        return quote_with_intraday(quote, self.cache.get_intraday(stock["symbol"]))

    def remove_watchlist_item(self, symbol: str) -> bool:
        return self.cache.remove_watchlist(symbol)

    def request_refresh(self, background_refresh=None) -> dict:
        if not self._refresh_lock.acquire(blocking=False):
            return self._refresh_accepted_payload("刷新已在进行，请稍后查看最新数据")

        self._schedule_or_run(background_refresh, self._refresh_all_with_acquired_lock)
        return self._refresh_accepted_payload("刷新任务已开始，页面将继续显示最近一次缓存数据")

    def refresh_all(self) -> dict:
        if not self._refresh_lock.acquire(blocking=False):
            return self._refresh_accepted_payload("刷新已在进行，请稍后查看最新数据")

        return self._refresh_all_with_acquired_lock()

    def _refresh_all_with_acquired_lock(self) -> dict:
        started = now_text()
        errors: list[str] = []
        refreshed = 0
        try:
            try:
                refreshed += self.refresh_indices(lock_already_held=True)
            except Exception as exc:
                errors.append(f"indices: {exc}")
            try:
                refreshed += self.refresh_watchlist(lock_already_held=True)
            except Exception as exc:
                errors.append(f"watchlist: {exc}")
        finally:
            self._refresh_lock.release()

        status = "error" if errors and refreshed == 0 else "partial" if errors else "ok"
        message = "; ".join(errors) if errors else f"refreshed {refreshed} symbols"
        self.cache.log_refresh("manual", status, message, started, now_text())
        return {
            "status": status,
            "message": message,
            "updated_at": self.cache.latest_quote_update(),
            "refreshed": refreshed,
        }

    def _refresh_accepted_payload(self, message: str) -> dict:
        return {
            "status": "ok",
            "message": message,
            "updated_at": self.cache.latest_quote_update(),
            "refreshed": 0,
        }

    def refresh_indices(self, lock_already_held: bool = False) -> int:
        if not lock_already_held and not self._refresh_lock.acquire(blocking=False):
            return 0
        try:
            quotes = self.provider.get_indices_quotes()
            updated_at = now_text()
            refreshed = 0
            for quote in quotes:
                payload = {**quote, "data_status": get_refresh_cadence().data_status, "updated_at": updated_at}
                self.cache.upsert_quote(payload)
                try:
                    self.cache.replace_intraday(quote["symbol"], self.provider.get_index_intraday(quote["symbol"]))
                except Exception as exc:
                    logger.warning("index intraday refresh failed for %s: %s", quote["symbol"], exc)
                refreshed += 1
            return refreshed
        finally:
            if not lock_already_held:
                self._refresh_lock.release()

    def refresh_watchlist(self, lock_already_held: bool = False) -> int:
        if not lock_already_held and not self._refresh_lock.acquire(blocking=False):
            return 0
        try:
            updated_at = now_text()
            refreshed = 0
            for item in self.cache.list_watchlist():
                try:
                    quote = self.provider.get_stock_quote(item["symbol"])
                    self.cache.upsert_quote(
                        {**quote, "data_status": get_refresh_cadence().data_status, "updated_at": updated_at}
                    )
                    try:
                        self.cache.replace_intraday(item["symbol"], self.provider.get_stock_intraday(item["symbol"]))
                    except Exception as exc:
                        logger.warning("stock intraday refresh failed for %s: %s", item["symbol"], exc)
                    refreshed += 1
                except Exception as exc:
                    logger.warning("stock quote refresh failed for %s: %s", item["symbol"], exc)
            return refreshed
        finally:
            if not lock_already_held:
                self._refresh_lock.release()

    def health_payload(self) -> dict:
        db_ok = True
        db_error = None
        try:
            self.cache.list_watchlist()
        except Exception as exc:
            db_ok = False
            db_error = str(exc)

        akshare_ok = self.provider.healthcheck()
        return {
            "status": "ok" if db_ok else "error",
            "backend": True,
            "database": {"ok": db_ok, "path": str(self.cache.db_path), "error": db_error},
            "akshare": {"ok": akshare_ok, "source": self.provider.source_name},
            "last_quote_updated_at": self.cache.latest_quote_update(),
            "refresh_cadence": get_refresh_cadence().name.lower(),
        }

    def _cached_indices(self) -> list[dict]:
        definitions = {item.symbol: item for item in INDEX_DEFINITIONS}
        quotes = self.cache.get_quotes(INDEX_SYMBOLS)
        rows = []
        for symbol in INDEX_SYMBOLS:
            quote = next((item for item in quotes if item["symbol"] == symbol), None)
            if quote:
                definition = definitions[symbol]
                quote["name"] = quote.get("name") or definition.name
                quote["market"] = quote.get("market") or definition.market
                rows.append(quote_with_intraday(quote, self.cache.get_intraday(symbol)))
        return rows

    def _cached_watchlist(self) -> list[dict]:
        rows = []
        for item in self.cache.list_watchlist():
            quote = self.cache.get_quote(item["symbol"]) or item
            merged = {**item, **quote}
            rows.append(quote_with_intraday(merged, self.cache.get_intraday(item["symbol"])))
        return rows

    def _combined_status(self, items: list[dict]) -> str:
        if not items:
            return "cache"
        statuses = {item.get("data_status") for item in items}
        if "realtime" in statuses:
            return "realtime"
        if "exception" in statuses:
            return "exception"
        return "cache"

    def _schedule_or_run(self, background_refresh, fn) -> None:
        if background_refresh is not None:
            background_refresh.add_task(fn)
        else:
            threading.Thread(target=fn, daemon=True).start()


_service: MarketDataService | None = None


def create_market_data_service(db_path: Path | str | None = None) -> MarketDataService:
    from app.services.akshare_provider import AkshareProvider

    path = Path(db_path) if db_path else get_db_path()
    init_database(path)
    return MarketDataService(cache=CacheService(path), provider=AkshareProvider())


def get_market_data_service() -> MarketDataService:
    global _service
    if _service is None:
        _service = create_market_data_service()
    return _service


def reset_market_data_service_for_tests(service: MarketDataService | None = None) -> None:
    global _service
    _service = service
