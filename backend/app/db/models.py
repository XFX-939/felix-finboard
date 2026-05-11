from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IndexDefinition:
    symbol: str
    name: str
    market: str


INDEX_DEFINITIONS = [
    IndexDefinition(symbol="000001", name="上证指数", market="SH"),
    IndexDefinition(symbol="399001", name="深证成指", market="SZ"),
    IndexDefinition(symbol="399006", name="创业板指", market="SZ"),
]


INDEX_SYMBOLS = [item.symbol for item in INDEX_DEFINITIONS]
