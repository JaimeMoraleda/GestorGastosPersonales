from database import db
from services.categories import get_all_categories, get_categories, resolve_category
from services.expense_manager import edit_transaction, register_transaction
from services.transaction_filters import filter_transactions
from tests.base import DatabaseTestCase


class TransactionTests(DatabaseTestCase):

    def test_register_and_read(self):
        tid = register_transaction("expense", "Ocio", "cine", "12,5", "2026-03-01")
        row = db.get_transaction(tid)
        self.assertEqual(row[1:], ("2026-03-01", "expense", "Ocio", "cine", 12.5))

    def test_unpadded_date_is_stored_as_iso(self):
        tid = register_transaction("expense", "Ocio", "", 5, "2026-3-1")
        self.assertEqual(db.get_transaction(tid)[1], "2026-03-01")

    def test_nan_and_inf_are_rejected(self):
        for bad in (float("nan"), float("inf"), "nan"):
            with self.assertRaises(ValueError):
                register_transaction("expense", "Ocio", "", bad, "2026-03-01")
        self.assertEqual(db.get_transactions(), [])

    def test_invalid_data_does_not_save(self):
        cases = [
            ("otro", "Ocio", 5, "2026-03-01"),
            ("expense", "   ", 5, "2026-03-01"),
            ("expense", "Ocio", 0, "2026-03-01"),
            ("expense", "Ocio", 5, "2026-02-31"),
        ]
        for t, c, a, d in cases:
            with self.assertRaises(ValueError):
                register_transaction(t, c, "", a, d)
        self.assertEqual(db.get_transactions(), [])

    def test_category_case_is_unified(self):
        register_transaction("expense", "Alimentación", "", 10, "2026-03-01")
        tid = register_transaction("expense", "  alimentación ", "", 5, "2026-03-02")
        self.assertEqual(db.get_transaction(tid)[3], "Alimentación")
        self.assertEqual(
            len([c for c in get_categories("expense")
                 if c.casefold() == "alimentación"]), 1)

    def test_new_category_is_kept_as_typed(self):
        self.assertEqual(resolve_category("expense", "Mascotas"), "Mascotas")
        register_transaction("expense", "Mascotas", "", 5, "2026-03-01")
        self.assertIn("Mascotas", get_categories("expense"))
        self.assertNotIn("Mascotas", get_categories("income"))

    def test_edit(self):
        tid = register_transaction("expense", "Ocio", "cine", 10, "2026-03-01")
        edit_transaction(tid, "income", "Salario", "extra", "20", "2026-03-05")
        self.assertEqual(
            db.get_transaction(tid)[1:], ("2026-03-05", "income", "Salario", "extra", 20.0))

    def test_edit_missing_or_invalid(self):
        with self.assertRaises(ValueError):
            edit_transaction(999, "expense", "Ocio", "", 5, "2026-03-01")
        with self.assertRaises(ValueError):
            edit_transaction(0, "expense", "Ocio", "", 5, "2026-03-01")

    def test_edit_invalid_leaves_data_untouched(self):
        tid = register_transaction("expense", "Ocio", "cine", 10, "2026-03-01")
        with self.assertRaises(ValueError):
            edit_transaction(tid, "expense", "Ocio", "cine", "abc", "2026-03-01")
        self.assertEqual(db.get_transaction(tid)[5], 10.0)

    def test_delete(self):
        tid = register_transaction("expense", "Ocio", "", 5, "2026-03-01")
        self.assertEqual(db.delete_transaction(tid), 1)
        self.assertEqual(db.delete_transaction(tid), 0)


class FilterTests(DatabaseTestCase):

    def setUp(self):
        super().setUp()
        register_transaction("income", "Salario", "nómina", 1000, "2026-03-01")
        register_transaction("expense", "Ocio", "cine 100%", 12, "2026-03-10")
        register_transaction("expense", "Ocio", "cine_2", 8, "2026-04-01")
        register_transaction("expense", "Transporte", "bus", 3, "2026-04-02")

    def test_by_type(self):
        self.assertEqual(len(filter_transactions(transaction_type="Ingreso")), 1)
        self.assertEqual(len(filter_transactions(transaction_type="Gasto")), 3)

    def test_income_category_is_filterable(self):
        self.assertIn("Salario", get_all_categories())
        self.assertEqual(len(filter_transactions(category="Salario")), 1)

    def test_date_range_is_inclusive(self):
        rows = filter_transactions(start_date="2026-03-10", end_date="2026-04-01")
        self.assertEqual(len(rows), 2)

    def test_bad_ranges(self):
        with self.assertRaises(ValueError):
            filter_transactions(start_date="2026-04-01", end_date="2026-03-01")
        with self.assertRaises(ValueError):
            filter_transactions(start_date="ayer")
        with self.assertRaises(ValueError):
            filter_transactions(transaction_type="xxx")

    def test_search_wildcards_are_literal(self):
        self.assertEqual(len(filter_transactions(search_text="%")), 1)
        self.assertEqual(len(filter_transactions(search_text="_")), 1)
        self.assertEqual(len(filter_transactions(search_text="CINE")), 2)
