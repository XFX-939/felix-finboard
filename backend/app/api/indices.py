from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks

from app.services.market_data import get_market_data_service


router = APIRouter(prefix="/api", tags=["indices"])


@router.get("/indices")
def get_indices(background_tasks: BackgroundTasks):
    return get_market_data_service().get_indices_payload(background_tasks)
