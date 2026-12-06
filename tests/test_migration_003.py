import sqlite3
from unittest.mock import patch

from database import db, migrations
from database.backup import list_backups
from tests.base import DatabaseTestCase


def rows():
    connection = db.connect()
    try:
        return connection.execute(
            "SELECT name, type, color, icon, is_active FROM categories ORDER BY type, name"
        ).fetchall()
    finally:
        connection.close()


def downgrade_to_v2():
    """Deja la base de datos como estaba antes de la migración 003."""
    connection = db.connect()
    connection.execute("DROP TABLE categories")
    connection.execute("PRAGMA user_version = 2")
    connection.commit()
    connection.close()


def initialize_until_v3():
    """Aplica solo hasta la migración 003 (las siguientes se prueban aparte)."""
    only = [m for m in migrations.MIGRATIONS if m.VERSION <= 3]

    with patch.object(migrations, "MIGRATIONS", only):
        db.initialize_database()


class CategoriesMigrationTests(DatabaseTestCase):

    def test_existing_data_fills_the_table(self):
        db.add_transaction("2026-03-01", "income", "Salario", "", 1000)
        db.add_transaction("2026-03-02", "expense", "Ocio", "", 10)
        db.add_transaction("2026-03-03", "expense", "Alimentación", "", 20)
        db.add_transaction("2026-03-03", "expense", "alimentación", "", 5)  # variante
        db.add_budget("Salud", "2026-03", 50)           # solo en presupuestos
        db.add_budget("Ocio", "2026-03", 50)
        downgrade_to_v2()

        initialize_until_v3()

        found = [(n, t) for n, t, *_ in rows()]
        self.assertEqual(found, [
            ("Alimentación", "expense"), ("Ocio", "expense"),
            ("Salud", "expense"), ("Salario", "income"),
        ])

    def test_colors_are_valid_and_distinct_within_a_type(self):
        for i in range(5):
            db.add_transaction("2026-03-01", "expense", f"Cat{i}", "", 1)
        downgrade_to_v2()
        initialize_until_v3()
        colors = [c for _, t, c, _, _ in rows() if t == "expense"]
        self.assertEqual(len(set(colors)), 5)
        for color in colors:
            self.assertRegex(color, r"^#[0-9A-F]{6}$")

    def test_all_seeded_categories_are_active_with_no_icon(self):
        db.add_transaction("2026-03-01", "expense", "Ocio", "", 1)
        downgrade_to_v2()
        initialize_until_v3()
        self.assertEqual([(r[3], r[4]) for r in rows()], [("", 1)])

    def test_transactions_and_budgets_are_untouched(self):
        db.add_transaction("2026-03-02", "expense", "ocio", "x", 10.5)
        db.add_budget("Ocio", "2026-03", 50)
        before = (db.get_transactions(), db.get_budgets())
        downgrade_to_v2()
        initialize_until_v3()
        self.assertEqual((db.get_transactions(), db.get_budgets()), before)

    def test_backup_is_created_before_migrating(self):
        db.add_transaction("2026-03-02", "expense", "Ocio", "", 10)
        downgrade_to_v2()
        initialize_until_v3()
        backups = [b.name for b in list_backups(db.DATABASE_PATH)]
        self.assertEqual(len(backups), 1)
        self.assertIn("antes_de_v3", backups[0])

    def test_running_again_changes_nothing(self):
        db.add_transaction("2026-03-02", "expense", "Ocio", "", 10)
        downgrade_to_v2()
        initialize_until_v3()
        first = rows()
        initialize_until_v3()
        self.assertEqual(rows(), first)
        self.assertEqual(len(list_backups(db.DATABASE_PATH)), 1)

    def test_names_are_unique_ignoring_case_per_type(self):
        connection = db.connect()
        connection.execute(
            "INSERT INTO categories (name, type, color) VALUES ('Zeta', 'expense', '#000000')")
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO categories (name, type, color) VALUES ('zeta', 'expense', '#000000')")
        connection.execute(                       # otro tipo: permitido
            "INSERT INTO categories (name, type, color) VALUES ('zeta', 'income', '#000000')")
        connection.close()

    def test_type_is_restricted(self):
        connection = db.connect()
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO categories (name, type, color) VALUES ('X', 'otro', '#000000')")
        connection.close()

    def test_schema_version_is_latest(self):
        connection = db.connect()
        try:
            self.assertEqual(
                migrations.get_schema_version(connection), migrations.get_latest_version())
            self.assertGreaterEqual(migrations.get_latest_version(), 3)
        finally:
            connection.close()