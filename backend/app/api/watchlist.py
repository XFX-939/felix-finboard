from __future__ import annotations

from pydantic import BaseModel
from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.services.market_data import (
    StockAlreadyExists,
    StockNotFound,
    ProviderUnavailable,
    get_market_data_service,
)


router = APIRouter(prefix="/api", tags=["watchlist"])


class AddWatchlistRequest(BaseModel):
    query: str


@router.get("/watchlist")
def get_watchlist(background_tasks: BackgroundTasks):
    return get_market_data_service().get_watchlist_payload(background_tasks)


@router.post("/watchlist")
def add_watchlist_item(payload: AddWatchlistRequest):
    try:
        stock = get_market_data_service().add_watchlist_item(payload.query)
    except StockAlreadyExists:
        raise HTTPException(status_code=409, detail="已在自选股中")
    except StockNotFound:
        raise HTTPException(status_code=404, detail="未找到股票")
    except ProviderUnavailable:
        raise HTTPException(status_code=503, detail="行情源暂不可用，无法校验股票")
    return {"status": "ok", "stock": stock}


@router.delete("/watchlist/{symbol}")
def delete_watchlist_item(symbol: str):
    deleted = get_market_data_service().remove_watchlist_item(symbol)
    return {"status": "ok", "deleted": deleted, "symbol": symbol}
