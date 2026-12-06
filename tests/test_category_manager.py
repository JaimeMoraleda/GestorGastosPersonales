import sqlite3
import unittest

from database import category_db, db
from services import category_manager as cm
from tests.base import DatabaseTestCase


class CategoryTestCase(DatabaseTestCase):
    """Parte de una tabla de categorías vacía (sin las de por defecto)."""

    def setUp(self):
        super().setUp()
        connection = db.connect()
        connection.execute("DELETE FROM categories")
        connection.commit()
        connection.close()


def expense(category, amount, date="2026-03-05"):
    return db.add_transaction(date, "expense", category, "", amount)


def income(category, amount, date="2026-03-01"):
    return db.add_transaction(date, "income", category, "", amount)


def names(transaction_type=None, **kwargs):
    return [c["name"] for c in cm.list_categories(transaction_type, **kwargs)]


class CreateTests(CategoryTestCase):

    def test_create_and_list(self):
        category_id = cm.create_category("Ocio", "expense", "#4c78c9", "🎬")
        category = cm.find_category(category_id)
        self.assertEqual(category["name"], "Ocio")
        self.assertEqual(category["color"], "#4C78C9")     # se normaliza
        self.assertEqual(category["icon"], "🎬")
        self.assertTrue(category["active"])

    def test_name_is_cleaned(self):
        cid = cm.create_category("  Comida   fuera \n", "expense")
        self.assertEqual(cm.find_category(cid)["name"], "Comida fuera")

    def test_automatic_colors_are_different(self):
        a = cm.create_category("A", "expense")
        b = cm.create_category("B", "expense")
        self.assertNotEqual(cm.find_category(a)["color"], cm.find_category(b)["color"])

    def test_invalid_names(self):
        for bad in ("", "   ", None, 5, "x" * (cm.MAX_NAME_LENGTH + 1)):
            with self.subTest(name=bad):
                with self.assertRaises(ValueError):
                    cm.create_category(bad, "expense")
        self.assertEqual(cm.list_categories(), [])

    def test_name_of_exactly_the_maximum_length_is_valid(self):
        cm.create_category("x" * cm.MAX_NAME_LENGTH, "expense")

    def test_invalid_type_color_and_icon(self):
        with self.assertRaises(ValueError):
            cm.create_category("Ocio", "otro")
        for bad in ("rojo", "#12345", "#GGGGGG", 7):
            with self.subTest(color=bad):
                with self.assertRaises(ValueError):
                    cm.create_category("Ocio", "expense", color=bad)
        with self.assertRaises(ValueError):
            cm.create_category("Ocio", "expense", icon="x" * 9)
        self.assertEqual(cm.list_categories(), [])

    def test_duplicates_ignore_case_but_not_type(self):
        cm.create_category("Ocio", "expense")
        for bad in ("ocio", "OCIO", " Ocio "):
            with self.subTest(name=bad):
                with self.assertRaises(ValueError):
                    cm.create_category(bad, "expense")
        cm.create_category("Ocio", "income")           # otro tipo: permitido
        self.assertEqual(len(cm.list_categories()), 2)

    def test_accented_duplicates_are_detected(self):
        cm.create_category("Alimentación", "expense")
        with self.assertRaises(ValueError):
            cm.create_category("ALIMENTACIÓN", "expense")

    def test_duplicate_of_an_archived_category_says_so(self):
        cid = cm.create_category("Ocio", "expense")
        cm.archive_category(cid)
        with self.assertRaises(ValueError) as caught:
            cm.create_category("ocio", "expense")
        self.assertIn("archivada", str(caught.exception))

    def test_sorted_without_accents_or_case(self):
        for name in ("zeta", "Álvaro", "ana", "Beta"):
            cm.create_category(name, "expense")
        self.assertEqual(names("expense"), ["Álvaro", "ana", "Beta", "zeta"])


class EnsureTests(CategoryTestCase):

    def test_creates_when_missing_and_reuses_when_present(self):
        first = cm.ensure_category("Ocio", "expense")
        self.assertEqual(cm.ensure_category("ocio", "expense"), first)
        self.assertEqual(len(cm.list_categories()), 1)

    def test_restores_an_archived_category(self):
        cid = cm.create_category("Ocio", "expense")
        cm.archive_category(cid)
        self.assertEqual(cm.ensure_category("Ocio", "expense"), cid)
        self.assertTrue(cm.find_category(cid)["active"])


class EditTests(CategoryTestCase):

    def setUp(self):
        super().setUp()
        self.ocio = cm.create_category("Ocio", "expense", "#4C78C9")
        self.salud = cm.create_category("Salud", "expense", "#2FA37A")
        self.income_ocio = cm.create_category("Ocio", "income", "#E0674F")
        expense("Ocio", 10)
        expense("ocio", 5)                       # variante antigua
        expense("Salud", 7)
        income("Ocio", 100)                      # NO debe tocarse
        db.add_budget("Ocio", "2026-03", 50)
        db.add_budget("Salud", "2026-03", 20)

    def test_rename_updates_transactions_and_budgets(self):
        cm.edit_category(self.ocio, "Tiempo libre", "#4C78C9")
        self.assertEqual(cm.find_category(self.ocio)["name"], "Tiempo libre")
        categories = [(t[2], t[3]) for t in db.get_transactions()]
        self.assertEqual(categories.count(("expense", "Tiempo libre")), 2)
        self.assertIn(("income", "Ocio"), categories)       # el ingreso sigue igual
        self.assertEqual(sorted(b[1] for b in db.get_budgets()), ["Salud", "Tiempo libre"])

    def test_rename_does_not_change_amounts(self):
        before = sorted(t[5] for t in db.get_transactions())
        cm.edit_category(self.ocio, "Tiempo libre", "#4C78C9")
        self.assertEqual(sorted(t[5] for t in db.get_transactions()), before)

    def test_case_only_rename(self):
        cm.edit_category(self.salud, "SALUD", "#2FA37A")
        self.assertEqual(cm.find_category(self.salud)["name"], "SALUD")
        self.assertIn("SALUD", [t[3] for t in db.get_transactions()])

    def test_style_change_keeps_everything_else(self):
        cm.edit_category(self.ocio, "Ocio", "#123456", "🎬")
        category = cm.find_category(self.ocio)
        self.assertEqual((category["color"], category["icon"]), ("#123456", "🎬"))
        self.assertEqual(len(db.get_transactions()), 4)

    def test_rename_to_an_existing_name_is_refused_and_changes_nothing(self):
        before = db.get_transactions()
        with self.assertRaises(ValueError):
            cm.edit_category(self.ocio, "salud", "#4C78C9")
        self.assertEqual(cm.find_category(self.ocio)["name"], "Ocio")
        self.assertEqual(db.get_transactions(), before)

    def test_invalid_data_changes_nothing(self):
        for name, color in (("", "#4C78C9"), ("Ocio", "azul")):
            with self.subTest(name=name, color=color):
                with self.assertRaises(ValueError):
                    cm.edit_category(self.ocio, name, color)
        self.assertEqual(cm.find_category(self.ocio)["name"], "Ocio")

    def test_missing_category(self):
        for bad in (9999, "x", None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    cm.edit_category(bad, "Algo", "#4C78C9")

    def test_failed_rename_is_rolled_back_entirely(self):
        # Dos presupuestos del mismo mes que solo difieren en mayúsculas
        # (herencia de datos antiguos) hacen fallar el cambio de nombre.
        connection = db.connect()
        connection.execute(
            "INSERT INTO budgets (category, month, amount_cents) VALUES ('ocio', '2026-03', 100)")
        connection.commit()
        connection.close()
        before = db.get_transactions()
        with self.assertRaises(ValueError):
            cm.edit_category(self.ocio, "ocio", "#4C78C9")
        self.assertEqual(cm.find_category(self.ocio)["name"], "Ocio")
        self.assertEqual(db.get_transactions(), before)


class ArchiveAndDeleteTests(CategoryTestCase):

    def test_archive_hides_but_keeps_data(self):
        cid = cm.create_category("Ocio", "expense")
        expense("Ocio", 10)
        cm.archive_category(cid)
        self.assertEqual(names("expense"), [])
        self.assertEqual(names("expense", include_inactive=True), ["Ocio"])
        self.assertEqual(len(db.get_transactions()), 1)
        cm.restore_category(cid)
        self.assertEqual(names("expense"), ["Ocio"])

    def test_delete_unused(self):
        cid = cm.create_category("Ocio", "expense")
        cm.delete_category(cid)
        self.assertIsNone(cm.find_category(cid))

    def test_delete_used_by_transactions_is_refused(self):
        cid = cm.create_category("Ocio", "expense")
        expense("ocio", 10)
        with self.assertRaises(ValueError) as caught:
            cm.delete_category(cid)
        self.assertIn("1 movimiento", str(caught.exception))
        self.assertIsNotNone(cm.find_category(cid))

    def test_delete_used_by_budgets_is_refused(self):
        cid = cm.create_category("Ocio", "expense")
        db.add_budget("Ocio", "2026-03", 50)
        with self.assertRaises(ValueError) as caught:
            cm.delete_category(cid)
        self.assertIn("presupuesto", str(caught.exception))

    def test_income_category_is_not_blocked_by_an_expense_with_the_same_name(self):
        expense_id = cm.create_category("Extra", "expense")
        income_id = cm.create_category("Extra", "income")
        expense("Extra", 10)
        cm.delete_category(income_id)                 # no tiene ingresos
        with self.assertRaises(ValueError):
            cm.delete_category(expense_id)

    def test_missing(self):
        for action in (cm.delete_category, cm.archive_category, cm.restore_category):
            with self.subTest(action=action.__name__):
                with self.assertRaises(ValueError):
                    action(9999)


class MergeTests(CategoryTestCase):

    def setUp(self):
        super().setUp()
        self.a = cm.create_category("Comida", "expense")
        self.b = cm.create_category("Alimentación", "expense")
        self.inc = cm.create_category("Salario", "income")
        self.inc2 = cm.create_category("Comida", "income")

    def test_transactions_move_and_source_disappears(self):
        expense("Comida", 10)
        expense("comida", 5)
        expense("Alimentación", 20)
        income("Comida", 99)                         # otro tipo: no se toca
        result = cm.merge_categories(self.a, self.b)
        self.assertEqual(result["transactions"], 2)
        self.assertEqual(result["target"], "Alimentación")
        self.assertIsNone(cm.find_category(self.a))
        expenses = [t for t in db.get_transactions() if t[2] == "expense"]
        self.assertEqual({t[3] for t in expenses}, {"Alimentación"})
        self.assertEqual(sum(t[5] for t in expenses), 35)
        self.assertIn("Comida", [t[3] for t in db.get_transactions() if t[2] == "income"])

    def test_total_spending_is_preserved(self):
        for amount in (0.1, 0.2, 12.34):
            expense("Comida", amount)
        expense("Alimentación", 7.77)
        before = round(sum(t[5] for t in db.get_transactions()), 2)
        cm.merge_categories(self.a, self.b)
        self.assertEqual(round(sum(t[5] for t in db.get_transactions()), 2), before)

    def test_budgets_are_moved_or_summed_exactly(self):
        db.add_budget("Comida", "2026-03", 0.10)      # coincide con el de abajo
        db.add_budget("Alimentación", "2026-03", 0.20)
        db.add_budget("Comida", "2026-04", 50)        # solo la origen
        result = cm.merge_categories(self.a, self.b)
        self.assertEqual((result["budgets_summed"], result["budgets_moved"]), (1, 1))
        budgets = {b[2]: (b[1], b[3]) for b in db.get_budgets()}
        self.assertEqual(budgets["2026-03"], ("Alimentación", 0.3))   # 0.1 + 0.2 exacto
        self.assertEqual(budgets["2026-04"], ("Alimentación", 50.0))
        self.assertEqual(len(budgets), 2)

    def test_refusals(self):
        with self.assertRaises(ValueError):
            cm.merge_categories(self.a, self.a)
        with self.assertRaises(ValueError):
            cm.merge_categories(self.a, self.inc)     # tipos distintos
        with self.assertRaises(ValueError):
            cm.merge_categories(self.a, 9999)
        with self.assertRaises(ValueError):
            cm.merge_categories(9999, self.a)
        self.assertEqual(len(cm.list_categories()), 4)

    def test_failed_merge_is_rolled_back(self):
        expense("Comida", 10)
        # Provoca un fallo a mitad: el borrado final de la categoría origen
        connection = db.connect()
        connection.execute(
            "CREATE TRIGGER no_delete BEFORE DELETE ON categories "
            "BEGIN SELECT RAISE(ABORT, 'bloqueado'); END")
        connection.commit()
        connection.close()
        with self.assertRaises(sqlite3.DatabaseError):
            category_db.merge(self.a, self.b)
        self.assertEqual(db.get_transactions()[0][3], "Comida")   # nada cambió
        self.assertIsNotNone(cm.find_category(self.a))


class QueryTests(CategoryTestCase):

    def test_usage_counts(self):
        cm.create_category("Ocio", "expense")
        cm.create_category("Salud", "expense")
        expense("Ocio", 1)
        expense("ocio", 1)
        db.add_budget("Ocio", "2026-03", 10)
        usage = {c["name"]: (c["transactions"], c["budgets"])
                 for c in cm.list_categories(with_usage=True)}
        self.assertEqual(usage, {"Ocio": (2, 1), "Salud": (0, 0)})

    def test_color_map_includes_archived(self):
        a = cm.create_category("Ocio", "expense", "#4C78C9")
        cm.create_category("Salario", "income", "#2FA37A")
        cm.archive_category(a)
        self.assertEqual(cm.get_color_map("expense"), {"Ocio": "#4C78C9"})
        with self.assertRaises(ValueError):
            cm.get_color_map("otro")

    def test_filter_by_type(self):
        cm.create_category("Ocio", "expense")
        cm.create_category("Salario", "income")
        self.assertEqual(names("income"), ["Salario"])
        with self.assertRaises(ValueError):
            cm.list_categories("otro")

    def test_find_with_invalid_id(self):
        for bad in (None, "x", 9999):
            self.assertIsNone(cm.find_category(bad))


if __name__ == "__main__":
    unittest.main()