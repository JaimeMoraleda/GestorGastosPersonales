import unittest

from unittest.mock import MagicMock, patch
from database import db
from services import category_colors as service
from tests.base import DatabaseTestCase


def insert(kind, name, color, active=1):
    """Inserta una categoría directamente (nombres de prueba, sin chocar con
    las que haya creado ya la migración)."""

    connection = db.connect()
    try:
        connection.execute(
            "INSERT INTO categories (name, type, color, icon, is_active) "
            "VALUES (?, ?, ?, '', ?)",
            (name, kind, color, active))
        connection.commit()
    finally:
        connection.close()


class ColorMapTests(DatabaseTestCase):

    def test_maps_are_split_by_type(self):
        insert("expense", "Zz Prueba Gasto", "#112233")
        insert("income", "Zz Prueba Ingreso", "#445566")
        maps = service.get_color_maps()
        self.assertEqual(maps["expense"]["zz prueba gasto"], "#112233")
        self.assertEqual(maps["income"]["zz prueba ingreso"], "#445566")
        self.assertNotIn("zz prueba gasto", maps["income"])
        self.assertNotIn("zz prueba ingreso", maps["expense"])

    def test_empty_color_becomes_none(self):
        insert("expense", "Zz Sin Color", "")
        self.assertIsNone(service.get_color_maps()["expense"]["zz sin color"])

    def test_archived_categories_keep_their_color(self):
        insert("expense", "Zz Archivada", "#AABBCC", active=0)
        self.assertEqual(service.get_color_maps()["expense"]["zz archivada"], "#AABBCC")

    def test_lookup_ignores_case_and_none(self):
        insert("expense", "Zz Mayúsculas", "#123456")
        color_map = service.get_color_maps()["expense"]
        self.assertEqual(service.stored_color(color_map, "ZZ MAYÚSCULAS"), "#123456")
        self.assertIsNone(service.stored_color(color_map, "no existe"))
        self.assertIsNone(service.stored_color(color_map, None))

    def test_unknown_type_is_ignored(self):
        fake_connection = MagicMock()
        fake_connection.execute.return_value.fetchall.return_value = [
            ("Zz Tipo Raro", "raro", "#000001"),
            ("Zz Gasto", "expense", "#112233"),
            ("Zz Ingreso", "income", "#445566"),
        ]

        with patch(
            "services.category_colors.db.connect",
            return_value=fake_connection,
        ):
            maps = service.get_color_maps()

        self.assertEqual(set(maps), {"income", "expense"})
        self.assertNotIn("zz tipo raro", maps["income"])
        self.assertNotIn("zz tipo raro", maps["expense"])
        self.assertEqual(maps["expense"]["zz gasto"], "#112233")
        self.assertEqual(maps["income"]["zz ingreso"], "#445566")

    def test_missing_table_gives_empty_maps(self):
        connection = db.connect()
        try:
            connection.execute("DROP TABLE categories")
            connection.commit()
        finally:
            connection.close()
        self.assertEqual(service.get_color_maps(), {"income": {}, "expense": {}})

    def test_it_never_changes_the_data(self):
        insert("expense", "Zz Solo Lectura", "#778899")
        connection = db.connect()
        try:
            before = connection.execute("SELECT * FROM categories ORDER BY id").fetchall()
        finally:
            connection.close()
        service.get_color_maps()
        connection = db.connect()
        try:
            after = connection.execute("SELECT * FROM categories ORDER BY id").fetchall()
        finally:
            connection.close()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()