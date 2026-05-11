import tempfile
import unittest
from pathlib import Path

from app.db.database import init_database
from app.services.cache_service import CacheService


class CacheServiceTests(unittest.TestCase):
    def test_quote_cache_round_trip_with_intraday(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "finboard.db"
            init_database(db_path)
            cache = CacheService(db_path)

            cache.upsert_quote(
                {
                    "symbol": "000001",
                    "name": "上证指数",
                    "market": "SH",
                    "latest_price": 3120.55,
                    "change_amount": 12.34,
                    "change_percent": 0.4,
                    "volume": 123456,
                    "turnover": 3456789,
                    "data_status": "realtime",
                    "updated_at": "2026-05-11 10:30:00",
                }
            )
            cache.replace_intraday(
                "000001",
                [
                    {"time": "09:30", "price": 3108.21, "volume": 123456},
                    {"time": "09:31", "price": 3110.0, "volume": 654321},
                ],
            )

            quote = cache.get_quote("000001")
            intraday = cache.get_intraday("000001")

            self.assertIsNotNone(quote)
            self.assertEqual(quote["name"], "上证指数")
            self.assertEqual(quote["data_status"], "realtime")
            self.assertEqual(intraday[0]["time"], "09:30")
            self.assertEqual(intraday[1]["price"], 3110.0)
