from constants import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES
from database import db
from services import category_manager as cm
from services.budget_manager import create_budget
from services.categories import (
    get_all_categories, get_categories, resolve_category,
)
from services.expense_manager import edit_transaction, register_transaction
from services.transaction_filters import get_filter_categories
from tests.base import DatabaseTestCase


def table_names(category_type, include_inactive=True):
    return [c["name"] for c in cm.list_categories(category_type, include_inactive)]


class SelectorTests(DatabaseTestCase):

    def test_defaults_on_a_new_database(self):
        self.assertEqual(get_categories("expense"), DEFAULT_EXPENSE_CATEGORIES)
        self.assertEqual(get_categories("income"), DEFAULT_INCOME_CATEGORIES)

    def test_accepts_interface_labels(self):
        self.assertEqual(get_categories("Gasto"), DEFAULT_EXPENSE_CATEGORIES)
        with self.assertRaises(ValueError):
            get_categories("otro")

    def test_new_category_appears_and_archived_one_disappears(self):
        cm.create_category("Mascotas", "expense")
        self.assertEqual(get_categories("expense")[-1], "Mascotas")
        cm.archive_category(
            next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio"))
        self.assertNotIn("Ocio", get_categories("expense"))

    def test_categories_used_in_data_always_appear_even_if_not_in_the_table(self):
        db.add_transaction("2026-03-01", "expense", "Huérfana", "", 5)
        db.add_budget("Otra", "2026-03", 10)
        self.assertIn("Huérfana", get_categories("expense"))
        self.assertIn("Otra", get_categories("expense"))
        self.assertNotIn("Huérfana", get_categories("income"))

    def test_an_archived_category_stays_hidden_even_if_it_has_movements(self):
        register_transaction("expense", "Ocio", "", 5, "2026-03-01")
        ocio = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio")
        cm.archive_category(ocio)
        self.assertNotIn("Ocio", get_categories("expense"))

    def test_resolve_reuses_the_existing_spelling_even_if_archived(self):
        self.assertEqual(resolve_category("expense", "  alimentación "), "Alimentación")
        ocio = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio")
        cm.archive_category(ocio)
        self.assertEqual(resolve_category("expense", "OCIO"), "Ocio")
        self.assertEqual(resolve_category("expense", "Nueva  cosa"), "Nueva cosa")

    def test_resolve_validates(self):
        for bad in ("", "   ", None, "x" * 51):
            with self.assertRaises(ValueError):
                resolve_category("expense", bad)

    def test_filter_list_includes_archived_and_both_types(self):
        ocio = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio")
        cm.archive_category(ocio)
        everything = get_filter_categories()
        self.assertEqual(everything, get_all_categories())
        self.assertIn("Ocio", everything)
        self.assertIn("Salario", everything)
        self.assertEqual(everything, sorted(everything, key=str.casefold))
        self.assertEqual(len(everything), len({c.casefold() for c in everything}))


class RegisteringCreatesCategoriesTests(DatabaseTestCase):

    def test_new_category_is_created_with_a_color(self):
        register_transaction("expense", "  Mascotas  ", "", 12, "2026-03-01")
        category = next(c for c in cm.list_categories("expense") if c["name"] == "Mascotas")
        self.assertRegex(category["color"], r"^#[0-9A-F]{6}$")
        self.assertTrue(category["active"])

    def test_same_name_in_another_spelling_does_not_duplicate(self):
        register_transaction("expense", "MASCOTAS", "", 1, "2026-03-01")
        register_transaction("expense", "mascotas", "", 1, "2026-03-02")
        register_transaction("expense", "Mascotas", "", 1, "2026-03-03")
        matches = [n for n in table_names("expense") if n.casefold() == "mascotas"]
        self.assertEqual(matches, ["MASCOTAS"])
        self.assertEqual({t[3] for t in db.get_transactions()}, {"MASCOTAS"})

    def test_existing_default_is_not_duplicated(self):
        before = len(table_names("expense"))
        register_transaction("expense", "alimentación", "", 5, "2026-03-01")
        self.assertEqual(len(table_names("expense")), before)
        self.assertEqual(db.get_transactions()[0][3], "Alimentación")

    def test_an_archived_category_is_restored_when_used(self):
        ocio = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio")
        cm.archive_category(ocio)
        register_transaction("expense", "ocio", "", 5, "2026-03-01")
        self.assertIn("Ocio", get_categories("expense"))

    def test_income_and_expense_categories_are_separate(self):
        register_transaction("income", "Extra", "", 5, "2026-03-01")
        self.assertIn("Extra", table_names("income"))
        self.assertNotIn("Extra", table_names("expense"))

    def test_invalid_transaction_creates_nothing(self):
        before = len(cm.list_categories())
        for amount in ("abc", -5, 0):
            with self.assertRaises(ValueError):
                register_transaction("expense", "Fantasma", "", amount, "2026-03-01")
        with self.assertRaises(ValueError):
            register_transaction("expense", "Fantasma", "", 5, "2026-13-45")
        self.assertEqual(len(cm.list_categories()), before)
        self.assertEqual(db.get_transactions(), [])

    def test_edit_to_a_new_category_creates_it(self):
        tid = register_transaction("expense", "Ocio", "", 5, "2026-03-01")
        edit_transaction(tid, "expense", "Viajes", "", 5, "2026-03-01")
        self.assertIn("Viajes", table_names("expense"))
        self.assertEqual(db.get_transactions()[0][3], "Viajes")

    def test_edit_changing_type_uses_the_other_types_categories(self):
        tid = register_transaction("expense", "Ocio", "", 5, "2026-03-01")
        edit_transaction(tid, "income", "Premio", "", 5, "2026-03-01")
        self.assertIn("Premio", table_names("income"))
        self.assertNotIn("Premio", table_names("expense"))

    def test_edit_of_a_missing_movement_creates_nothing(self):
        before = len(cm.list_categories())
        with self.assertRaises(ValueError):
            edit_transaction(999, "expense", "Fantasma", "", 5, "2026-03-01")
        self.assertEqual(len(cm.list_categories()), before)

    def test_a_failure_while_creating_the_category_does_not_lose_the_movement(self):
        from unittest.mock import patch
        with patch("services.expense_manager.ensure_category", side_effect=RuntimeError("fallo")):
            tid = register_transaction("expense", "Mascotas", "", 5, "2026-03-01")
        self.assertIsNotNone(tid)
        self.assertEqual(len(db.get_transactions()), 1)
        self.assertIn("Mascotas", get_categories("expense"))   # sigue apareciendo


class BudgetsUseTheTableTests(DatabaseTestCase):

    def test_budget_for_a_category_created_in_the_table(self):
        cm.create_category("Mascotas", "expense")
        create_budget("mascotas", "2026-03", 40)
        self.assertEqual(db.get_budgets("2026-03")[0][1], "Mascotas")

    def test_budget_for_an_unknown_category_is_still_refused(self):
        with self.assertRaises(ValueError):
            create_budget("Inventada", "2026-03", 40)

    def test_budget_for_an_income_category_is_refused(self):
        with self.assertRaises(ValueError):
            create_budget("Salario", "2026-03", 40)

    def test_budget_for_an_archived_category_is_refused(self):
        ocio = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio")
        cm.archive_category(ocio)
        with self.assertRaises(ValueError):
            create_budget("Ocio", "2026-03", 40)


class RenameAndMergeStayConsistentTests(DatabaseTestCase):

    def test_renamed_category_shows_up_everywhere(self):
        register_transaction("expense", "Ocio", "", 5, "2026-03-01")
        create_budget("Ocio", "2026-03", 40)
        ocio = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Ocio")
        cm.edit_category(ocio, "Tiempo libre", "#4C78C9")
        self.assertIn("Tiempo libre", get_categories("expense"))
        self.assertNotIn("Ocio", get_categories("expense"))
        self.assertEqual(db.get_transactions()[0][3], "Tiempo libre")
        self.assertEqual(db.get_budgets()[0][1], "Tiempo libre")

    def test_merged_category_disappears_from_the_lists(self):
        register_transaction("expense", "Comida", "", 5, "2026-03-01")
        comida = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Comida")
        alimentacion = next(c["id"] for c in cm.list_categories("expense") if c["name"] == "Alimentación")
        cm.merge_categories(comida, alimentacion)
        self.assertNotIn("Comida", get_categories("expense"))
        self.assertEqual(db.get_transactions()[0][3], "Alimentación")