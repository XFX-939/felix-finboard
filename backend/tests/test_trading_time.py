import unittest
from datetime import datetime

from app.utils.trading_time import RefreshCadence, get_refresh_cadence


class TradingTimeTests(unittest.TestCase):
    def test_regular_session_refreshes_every_30_seconds(self):
        dt = datetime(2026, 5, 11, 10, 15, 0)

        cadence = get_refresh_cadence(dt)

        self.assertEqual(cadence, RefreshCadence.ACTIVE)
        self.assertEqual(cadence.interval_seconds, 30)
        self.assertEqual(cadence.data_status, "realtime")

    def test_lunch_session_uses_cache_friendly_cadence(self):
        dt = datetime(2026, 5, 11, 12, 10, 0)

        cadence = get_refresh_cadence(dt)

        self.assertEqual(cadence, RefreshCadence.LUNCH)
        self.assertEqual(cadence.interval_seconds, 300)
        self.assertEqual(cadence.data_status, "cache")

    def test_after_hours_returns_cache_status(self):
        dt = datetime(2026, 5, 11, 20, 0, 0)

        cadence = get_refresh_cadence(dt)

        self.assertEqual(cadence, RefreshCadence.CLOSED)
        self.assertIsNone(cadence.interval_seconds)
        self.assertEqual(cadence.data_status, "cache")
