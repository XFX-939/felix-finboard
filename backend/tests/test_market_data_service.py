import tempfile
import unittest
from pathlib import Path

from app.db.database import init_database
from app.services.cache_service import CacheService
from app.services.market_data import MarketDataProvider, MarketDataService


class FakeProvider(MarketDataProvider):
    source_name = "fake"

    def get_indices_quotes(self):
        return []

    def get_index_intraday(self, symbol: str):
        return []

    def search_stock(self, query: str):
        return None

    def get_stock_quote(self, symbol: str):
        return {}

    def get_stock_intraday(self, symbol: str):
        return []


class RecordingBackgroundTasks:
    def __init__(self):
        self.tasks = []

    def add_task(self, fn, *args, **kwargs):
        self.tasks.append((fn, args, kwargs))


class MarketDataServiceTests(unittest.TestCase):
    def create_service(self):
        tmp_dir = tempfile.TemporaryDirectory()
        db_path = Path(tmp_dir.name) / "finboard.db"
        init_database(db_path)
        service = MarketDataService(cache=CacheService(db_path), provider=FakeProvider())
        return tmp_dir, service

    def test_request_refresh_schedules_background_task_without_blocking(self):
        tmp_dir, service = self.create_service()
        self.addCleanup(tmp_dir.cleanup)
        background_tasks = RecordingBackgroundTasks()

        payload = service.request_refresh(background_tasks)

        self.assertEqual(payload["status"], "ok")
        self.assertIn("刷新任务已开始", payload["message"])
        self.assertEqual(payload["refreshed"], 0)
        self.assertEqual(len(background_tasks.tasks), 1)
        self.assertEqual(background_tasks.tasks[0][0].__name__, "_refresh_all_with_acquired_lock")

    def test_request_refresh_returns_running_message_when_locked(self):
        tmp_dir, service = self.create_service()
        self.addCleanup(tmp_dir.cleanup)
        background_tasks = RecordingBackgroundTasks()
        service._refresh_lock.acquire()
        self.addCleanup(service._refresh_lock.release)

        payload = service.request_refresh(background_tasks)

        self.assertEqual(payload["status"], "ok")
        self.assertIn("刷新已在进行", payload["message"])
        self.assertEqual(payload["refreshed"], 0)
        self.assertEqual(len(background_tasks.tasks), 0)
