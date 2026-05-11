from __future__ import annotations

from datetime import datetime, time
from enum import Enum
from zoneinfo import ZoneInfo


CN_TZ = ZoneInfo("Asia/Shanghai")


class RefreshCadence(Enum):
    PRELOAD = (30, "realtime")
    ACTIVE = (30, "realtime")
    LUNCH = (300, "cache")
    CLOSE_SNAPSHOT = (30, "realtime")
    CLOSED = (None, "cache")

    def __init__(self, interval_seconds: int | None, data_status: str) -> None:
        self.interval_seconds = interval_seconds
        self.data_status = data_status


def to_china_time(dt: datetime | None = None) -> datetime:
    value = dt or datetime.now(CN_TZ)
    if value.tzinfo is None:
        return value.replace(tzinfo=CN_TZ)
    return value.astimezone(CN_TZ)


def is_weekday(dt: datetime | None = None) -> bool:
    return to_china_time(dt).weekday() < 5


def get_refresh_cadence(dt: datetime | None = None) -> RefreshCadence:
    now = to_china_time(dt)
    if not is_weekday(now):
        return RefreshCadence.CLOSED

    current = now.time()
    if time(9, 25) <= current < time(9, 30):
        return RefreshCadence.PRELOAD
    if time(9, 30) <= current <= time(11, 30):
        return RefreshCadence.ACTIVE
    if time(11, 30) < current < time(13, 0):
        return RefreshCadence.LUNCH
    if time(13, 0) <= current <= time(15, 0):
        return RefreshCadence.ACTIVE
    if time(15, 5) <= current <= time(15, 10):
        return RefreshCadence.CLOSE_SNAPSHOT
    return RefreshCadence.CLOSED


def should_try_refresh(last_updated_at: str | None, dt: datetime | None = None) -> bool:
    cadence = get_refresh_cadence(dt)
    if cadence.interval_seconds is None:
        return False
    if not last_updated_at:
        return True

    try:
        last = datetime.fromisoformat(last_updated_at.replace(" ", "T"))
    except ValueError:
        return True
    now = to_china_time(dt).replace(tzinfo=None)
    return (now - last).total_seconds() >= cadence.interval_seconds
