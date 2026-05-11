from __future__ import annotations

import math
import os
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import datetime, timedelta
from typing import Any

from app.db.models import INDEX_DEFINITIONS
from app.services.market_data import MarketDataProvider, ProviderUnavailable, StockNotFound


INDEX_NAMES = {item.symbol: item for item in INDEX_DEFINITIONS}
INDEX_SECIDS = {
    "000001": "1.000001",
    "399001": "0.399001",
    "399006": "0.399006",
}


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(result):
        return None
    return result


def _market_for_symbol(symbol: str) -> str:
    if symbol.startswith("6"):
        return "SH"
    if symbol.startswith(("0", "3")):
        return "SZ"
    if symbol.startswith(("4", "8", "9")):
        return "BJ"
    return ""


class AkshareProvider(MarketDataProvider):
    source_name = "akshare"

    def __init__(self, timeout_seconds: float | None = None) -> None:
        self.timeout_seconds = timeout_seconds or float(os.getenv("AKSHARE_TIMEOUT_SECONDS", "20"))
        self._executor = ThreadPoolExecutor(max_workers=int(os.getenv("AKSHARE_WORKERS", "4")))
        self._stock_spot_cache: tuple[datetime, Any] | None = None
        self._stock_spot_sina_cache: tuple[datetime, Any] | None = None
        self._stock_code_name_cache: tuple[datetime, Any] | None = None

    def get_indices_quotes(self) -> list[dict]:
        quotes_by_symbol: dict[str, dict] = {}
        try:
            df = self._load_index_spot()
            for symbol, definition in INDEX_NAMES.items():
                row = self._find_row(df, symbol)
                if row is not None:
                    quotes_by_symbol[symbol] = self._index_quote_from_row(symbol, row, definition)
        except ProviderUnavailable:
            pass

        if len(quotes_by_symbol) < len(INDEX_NAMES):
            try:
                df = self._call("stock_zh_index_spot_sina", timeout_seconds=12)
                for symbol, definition in INDEX_NAMES.items():
                    if symbol in quotes_by_symbol:
                        continue
                    row = self._find_row(df, symbol)
                    if row is not None:
                        quotes_by_symbol[symbol] = self._index_quote_from_row(symbol, row, definition)
            except ProviderUnavailable:
                pass

        quotes: list[dict] = []
        for symbol, definition in INDEX_NAMES.items():
            if symbol in quotes_by_symbol:
                quotes.append(quotes_by_symbol[symbol])
        if not quotes:
            raise ProviderUnavailable("AKShare index spot returned no target indices")
        return quotes

    def get_index_intraday(self, symbol: str) -> list[dict]:
        start, end = self._recent_range()
        try:
            df = self._call(
                "index_zh_a_hist_min_em",
                timeout_seconds=float(os.getenv("AKSHARE_INTRADAY_TIMEOUT_SECONDS", "6")),
                attempts=1,
                symbol=symbol,
                period="1",
                start_date=start,
                end_date=end,
            )
            return self._normalize_intraday(df)
        except ProviderUnavailable:
            return self._eastmoney_intraday(symbol)

    def search_stock(self, query: str) -> dict | None:
        normalized = query.strip()
        df = self._stock_lookup_df()
        if df is None or df.empty:
            raise ProviderUnavailable("AKShare stock lookup returned empty data")

        exact_code = df[df["代码"].astype(str) == normalized]
        row = None
        if not exact_code.empty:
            row = exact_code.iloc[0]
        else:
            exact_name = df[df["名称"].astype(str) == normalized]
            if not exact_name.empty:
                row = exact_name.iloc[0]
            else:
                contains = df[df["名称"].astype(str).str.contains(normalized, na=False)]
                if not contains.empty:
                    row = contains.iloc[0]
        if row is None:
            return None
        symbol = str(row.get("代码"))
        return {
            "symbol": symbol,
            "name": str(row.get("名称")),
            "market": _market_for_symbol(symbol),
        }

    def get_stock_quote(self, symbol: str) -> dict:
        try:
            df = self._stock_spot_df(force_refresh=True)
        except ProviderUnavailable:
            df = self._stock_spot_sina_df(force_refresh=True)
        row = self._find_row(df, symbol)
        if row is None:
            raise StockNotFound(symbol)
        return {
            "symbol": symbol,
            "name": str(row.get("名称") or symbol),
            "market": _market_for_symbol(symbol),
            "latest_price": _safe_float(row.get("最新价")),
            "change_amount": _safe_float(row.get("涨跌额")),
            "change_percent": _safe_float(row.get("涨跌幅")),
            "volume": _safe_float(row.get("成交量")),
            "turnover": _safe_float(row.get("成交额")),
        }

    def get_stock_intraday(self, symbol: str) -> list[dict]:
        start, end = self._recent_range()
        try:
            df = self._call(
                "stock_zh_a_hist_min_em",
                timeout_seconds=float(os.getenv("AKSHARE_INTRADAY_TIMEOUT_SECONDS", "6")),
                attempts=1,
                symbol=symbol,
                start_date=start,
                end_date=end,
                period="1",
                adjust="",
            )
            return self._normalize_intraday(df)
        except ProviderUnavailable:
            return self._eastmoney_intraday(symbol)

    def healthcheck(self) -> bool:
        try:
            df = self._call("stock_zh_index_spot_sina", timeout_seconds=5)
            return df is not None and not df.empty
        except Exception:
            return False

    def _call(
        self,
        function_name: str,
        *args,
        timeout_seconds: float | None = None,
        attempts: int | None = None,
        **kwargs,
    ):
        try:
            import akshare as ak
        except Exception as exc:
            raise ProviderUnavailable("AKShare is not installed or cannot be imported") from exc

        func = getattr(ak, function_name)
        request_attempts = attempts or int(os.getenv("AKSHARE_RETRY_ATTEMPTS", "2"))
        last_error: Exception | None = None
        for attempt in range(1, request_attempts + 1):
            future = self._executor.submit(func, *args, **kwargs)
            try:
                return future.result(timeout=timeout_seconds or self.timeout_seconds)
            except TimeoutError as exc:
                future.cancel()
                last_error = exc
            except Exception as exc:
                last_error = exc
            if attempt < request_attempts:
                time.sleep(0.6 * attempt)
        if isinstance(last_error, TimeoutError):
            raise ProviderUnavailable(f"AKShare request timeout: {function_name}") from last_error
        raise ProviderUnavailable(f"AKShare request failed: {function_name}: {last_error}") from last_error

    def _load_index_spot(self):
        frames = []
        for category in ("沪深重要指数", "上证系列指数", "深证系列指数"):
            try:
                df = self._call("stock_zh_index_spot_em", symbol=category)
                if df is not None and not df.empty:
                    if self._contains_target_indices(df):
                        return df
                    frames.append(df)
            except ProviderUnavailable:
                continue
        if not frames:
            raise ProviderUnavailable("AKShare index spot unavailable")
        try:
            import pandas as pd

            return pd.concat(frames, ignore_index=True).drop_duplicates(subset=["代码"], keep="first")
        except Exception:
            return frames[0]

    def _contains_target_indices(self, df) -> bool:
        if df is None or df.empty or "代码" not in df.columns:
            return False
        symbols = set(df["代码"].astype(str).tolist())
        return set(INDEX_NAMES.keys()).issubset(symbols)

    def _stock_spot_df(self, force_refresh: bool = False):
        if self._stock_spot_cache and not force_refresh:
            created_at, df = self._stock_spot_cache
            if (datetime.now() - created_at).total_seconds() < 60:
                return df
        df = self._call("stock_zh_a_spot_em")
        self._stock_spot_cache = (datetime.now(), df)
        return df

    def _stock_spot_sina_df(self, force_refresh: bool = False):
        if self._stock_spot_sina_cache and not force_refresh:
            created_at, df = self._stock_spot_sina_cache
            if (datetime.now() - created_at).total_seconds() < 60:
                return df
        df = self._call("stock_zh_a_spot", timeout_seconds=25)
        self._stock_spot_sina_cache = (datetime.now(), df)
        return df

    def _stock_code_name_df(self):
        if self._stock_code_name_cache:
            created_at, df = self._stock_code_name_cache
            if (datetime.now() - created_at).total_seconds() < 3600:
                return df
        df = self._call("stock_info_a_code_name", timeout_seconds=15)
        df = df.rename(columns={"code": "代码", "name": "名称"})
        self._stock_code_name_cache = (datetime.now(), df)
        return df

    def _stock_lookup_df(self):
        try:
            return self._stock_code_name_df()
        except ProviderUnavailable:
            return self._stock_spot_df()

    def _find_row(self, df, symbol: str):
        if df is None or df.empty or "代码" not in df.columns:
            return None
        codes = df["代码"].astype(str)
        rows = df[(codes == symbol) | (codes.str.endswith(symbol))]
        if rows.empty:
            return None
        return rows.iloc[0]

    def _index_quote_from_row(self, symbol: str, row, definition) -> dict:
        return {
            "symbol": symbol,
            "name": str(row.get("名称") or definition.name),
            "market": definition.market,
            "latest_price": _safe_float(row.get("最新价")),
            "change_amount": _safe_float(row.get("涨跌额")),
            "change_percent": _safe_float(row.get("涨跌幅")),
            "volume": _safe_float(row.get("成交量")),
            "turnover": _safe_float(row.get("成交额")),
        }

    def _normalize_intraday(self, df) -> list[dict]:
        if df is None or df.empty or "时间" not in df.columns:
            return []
        rows = df.copy()
        rows["时间"] = rows["时间"].astype(str)
        latest_date = rows["时间"].str[:10].max()
        if latest_date and "-" in latest_date:
            rows = rows[rows["时间"].str.startswith(latest_date)]
        points = []
        for _, row in rows.tail(260).iterrows():
            timestamp = str(row.get("时间"))
            price = _safe_float(row.get("收盘") if row.get("收盘") is not None else row.get("最新价"))
            if price is None:
                continue
            points.append(
                {
                    "timestamp": timestamp,
                    "time": timestamp[11:16] if len(timestamp) >= 16 else timestamp[:5],
                    "price": price,
                    "volume": _safe_float(row.get("成交量")),
                }
            )
        return points

    def _recent_range(self) -> tuple[str, str]:
        now = datetime.now()
        start = (now - timedelta(days=7)).strftime("%Y-%m-%d 09:30:00")
        end = now.strftime("%Y-%m-%d 15:10:00")
        return start, end

    def _eastmoney_intraday(self, symbol: str) -> list[dict]:
        try:
            import requests
        except Exception as exc:
            raise ProviderUnavailable("requests is not installed") from exc

        secid = INDEX_SECIDS.get(symbol) or f"{'1' if symbol.startswith('6') else '0'}.{symbol}"
        response = requests.get(
            "https://push2his.eastmoney.com/api/qt/stock/trends2/get",
            params={
                "secid": secid,
                "fields1": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13",
                "fields2": "f51,f52,f53,f54,f55,f56,f57,f58",
                "iscr": "0",
                "iscca": "0",
                "ndays": "1",
            },
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=float(os.getenv("AKSHARE_INTRADAY_TIMEOUT_SECONDS", "6")),
        )
        response.raise_for_status()
        trends = (response.json().get("data") or {}).get("trends") or []
        points = []
        for item in trends:
            parts = str(item).split(",")
            if len(parts) < 6:
                continue
            price = _safe_float(parts[2])
            if price is None:
                continue
            points.append(
                {
                    "timestamp": parts[0],
                    "time": parts[0][11:16] if len(parts[0]) >= 16 else parts[0],
                    "price": price,
                    "volume": _safe_float(parts[5]),
                }
            )
        return points
