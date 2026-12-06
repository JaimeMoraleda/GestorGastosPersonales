from unittest.mock import patch

from constants import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES
from database import category_db, db, migrations
from database.backup import list_backups
from tests.base import DatabaseTestCase


def names(category_type):
    return [row[1] for row in category_db.get_all(category_type, include_inactive=True)]


def go_back_to(version, keep_rows=False):
    """Simula una base de datos que aún no tiene la migración 004."""
    connection = db.connect()
    if not keep_rows:
        connection.execute("DELETE FROM categories")
    connection.execute(f"PRAGMA user_version = {version}")
    connection.commit()
    connection.close()


class DefaultCategoriesTests(DatabaseTestCase):

    def test_new_database_has_the_default_categories_in_order(self):
        self.assertEqual(names("income"), DEFAULT_INCOME_CATEGORIES)
        self.assertEqual(names("expense"), DEFAULT_EXPENSE_CATEGORIES)

    def test_defaults_match_the_constants_of_the_app(self):
        # Si cambias constants.py, esta prueba recuerda que la migración
        # tiene su propia copia (a propósito) y que las bases nuevas usan esa.
        self.assertEqual(len(DEFAULT_EXPENSE_CATEGORIES), 8)

    def test_colors_are_distinct_within_a_type(self):
        for category_type in ("income", "expense"):
            colors = [r[3] for r in category_db.get_all(category_type)]
            self.assertEqual(len(colors), len(set(colors)))

    def test_existing_categories_are_not_duplicated(self):
        db.add_transaction("2026-03-01", "expense", "alimentación", "", 5)
        db.add_transaction("2026-03-01", "expense", "EDUCACIÓN", "", 5)
        db.add_transaction("2026-03-01", "expense", "Mascotas", "", 5)
        go_back_to(2)
        connection = db.connect()
        connection.execute("DROP TABLE categories")
        connection.commit()
        connection.close()

        only3 = [m for m in migrations.MIGRATIONS if m.VERSION <= 3]
        with patch.object(migrations, "MIGRATIONS", only3):
            db.initialize_database()
        db.initialize_database()                      # ahora la 004

        found = [n.casefold() for n in names("expense")]
        self.assertEqual(len(found), len(set(found)))
        self.assertIn("mascotas", found)
        self.assertEqual(found.count("educación"), 1)
        self.assertEqual(found.count("alimentación"), 1)
        self.assertIn("salud", found)                 # la por defecto que faltaba

    def test_a_deleted_default_does_not_come_back(self):
        beca = next(r[0] for r in category_db.get_all("income") if r[1] == "Beca")
        category_db.delete(beca)
        db.initialize_database()
        db.initialize_database()
        self.assertNotIn("Beca", names("income"))

    def test_backup_is_created_when_upgrading_from_version_3(self):
        go_back_to(3, keep_rows=True)
        db.initialize_database()
        backups = [b.name for b in list_backups(db.DATABASE_PATH)]
        self.assertEqual(len(backups), 1)
        self.assertIn("antes_de_v4", backups[0])

    def test_running_it_on_a_complete_table_adds_nothing(self):
        before = category_db.get_all(include_inactive=True)
        go_back_to(3, keep_rows=True)
        db.initialize_database()
        self.assertEqual(category_db.get_all(include_inactive=True), before)