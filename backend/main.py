from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.indices import router as indices_router
from app.api.refresh import router as refresh_router
from app.api.watchlist import router as watchlist_router
from app.db.database import init_database
from app.services.market_data import get_market_data_service
from app.services.scheduler import MarketScheduler


app = FastAPI(
    title="Felix FinBoard Market API",
    description="Personal market data cache service for Felix FinBoard.",
    version="0.1.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("FINBOARD_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(indices_router)
app.include_router(watchlist_router)
app.include_router(refresh_router)
app.include_router(health_router)

_scheduler: MarketScheduler | None = None


@app.on_event("startup")
def startup() -> None:
    global _scheduler
    init_database()
    _scheduler = MarketScheduler(get_market_data_service())
    _scheduler.start()


@app.on_event("shutdown")
def shutdown() -> None:
    if _scheduler:
        _scheduler.stop()
