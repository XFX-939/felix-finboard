from __future__ import annotations

from fastapi import APIRouter

from app.services.market_data import get_market_data_service


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health():
    return get_market_data_service().health_payload()
