import sqlite3
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from database import db, migrations
from database.backup import list_backups
from tests.base import DatabaseTestCase


def make_legacy_database(path):
    """Base de datos anterior a las migraciones: sin versión y con datos."""

    connection = sqlite3.connect(path)
    connection.execute("""
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL, type TEXT NOT NULL, category TEXT NOT NULL,
            description TEXT, amount REAL NOT NULL CHECK(amount > 0))
    """)
    connection.execute("""
        CREATE TABLE budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL, month TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0), UNIQUE(category, month))
    """)
    connection.execute(
        "INSERT INTO transactions (date,type,category,description,amount)"
        " VALUES ('2026-3-5','expense','Ocio','cine',10)")
    connection.execute(
        "INSERT INTO budgets (category,month,amount) VALUES ('Ocio','2026-3',50)")
    connection.commit()
    connection.close()


def schema_version():
    connection = db.connect()
    try:
        return migrations.get_schema_version(connection)
    finally:
        connection.close()


class MigrationTests(DatabaseTestCase):

    def test_new_database_reaches_latest_version(self):
        self.assertEqual(schema_version(), migrations.get_latest_version())

    def test_new_database_creates_no_backup(self):
        self.assertEqual(list_backups(db.DATABASE_PATH), [])

    def test_running_twice_changes_nothing(self):
        db.initialize_database()
        db.initialize_database()
        self.assertEqual(schema_version(), migrations.get_latest_version())
        self.assertEqual(list_backups(db.DATABASE_PATH), [])

    def test_legacy_database_keeps_data_and_gets_backup(self):
        legacy = Path(self._tmp.name) / "legacy.db"
        make_legacy_database(legacy)
        db.DATABASE_PATH = legacy

        db.initialize_database()

        # Datos conservados y normalizados
        self.assertEqual(db.get_transactions()[0][1:], ("2026-03-05", "expense", "Ocio", "cine", 10.0))
        self.assertEqual(db.get_budgets()[0][2], "2026-03")
        self.assertEqual(schema_version(), migrations.get_latest_version())

        # Copia previa con el contenido original
        backups = list_backups(legacy)
        self.assertEqual(len(backups), 1)
        copy = sqlite3.connect(backups[0])
        try:
            self.assertEqual(
                copy.execute("SELECT date FROM transactions").fetchone()[0],
                "2026-3-5")
            self.assertEqual(
                copy.execute("PRAGMA user_version").fetchone()[0], 0)
        finally:
            copy.close()

    def test_failed_migration_is_rolled_back(self):
        def broken_up(connection):
            connection.execute("CREATE TABLE should_not_exist (id INTEGER)")
            raise RuntimeError("fallo simulado")

        broken = SimpleNamespace(
            VERSION=migrations.get_latest_version() + 1,
            DESCRIPTION="migración rota",
            up=broken_up,
        )

        before = schema_version()

        with patch.object(migrations, "MIGRATIONS", migrations.MIGRATIONS + [broken]):
            with self.assertRaises(migrations.MigrationError):
                db.initialize_database()

        self.assertEqual(schema_version(), before)

        connection = db.connect()
        try:
            tables = [r[0] for r in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")]
        finally:
            connection.close()

        self.assertNotIn("should_not_exist", tables)
        # los datos originales siguen accesibles
        self.assertEqual(db.get_transactions(), [])