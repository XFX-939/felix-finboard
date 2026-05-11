from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks

from app.services.market_data import get_market_data_service


router = APIRouter(prefix="/api", tags=["refresh"])


@router.post("/refresh")
def refresh_market_data(background_tasks: BackgroundTasks):
    return get_market_data_service().request_refresh(background_tasks)
