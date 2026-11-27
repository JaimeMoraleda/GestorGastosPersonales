import tempfile
import unittest
from pathlib import Path

from database import db


class DatabaseTestCase(unittest.TestCase):
    """Cada test usa una base de datos temporal; nunca toca data/expenses.db."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._original_path = db.DATABASE_PATH
        db.DATABASE_PATH = Path(self._tmp.name) / "test.db"
        db.initialize_database()

    def tearDown(self):
        db.DATABASE_PATH = self._original_path
        self._tmp.cleanup()
