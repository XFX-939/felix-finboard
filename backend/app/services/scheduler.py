from __future__ import annotations

import os
import threading
import time

from app.services.market_data import MarketDataService
from app.utils.logger import get_logger
from app.utils.trading_time import get_refresh_cadence


logger = get_logger(__name__)


class MarketScheduler:
    def __init__(self, service: MarketDataService) -> None:
        self.service = service
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if os.getenv("FINBOARD_SCHEDULER_ENABLED", "true").lower() == "false":
            logger.info("market scheduler disabled")
            return
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, name="finboard-scheduler", daemon=True)
        self._thread.start()
        logger.info("market scheduler started")

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        initial_delay = int(os.getenv("FINBOARD_SCHEDULER_INITIAL_DELAY_SECONDS", "10"))
        if initial_delay > 0 and self._stop.wait(initial_delay):
            return
        while not self._stop.is_set():
            cadence = get_refresh_cadence()
            if cadence.interval_seconds is not None:
                try:
                    self.service.refresh_all()
                except Exception as exc:
                    logger.warning("scheduled refresh failed: %s", exc)
                sleep_seconds = cadence.interval_seconds
            else:
                sleep_seconds = 300
            self._stop.wait(sleep_seconds)
