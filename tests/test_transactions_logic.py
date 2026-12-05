import unittest

from services.budget_manager import check_budget_alert, create_budget
from services.expense_manager import register_transaction
from tests.base import DatabaseTestCase
from ui import view_logic as vl

# (id, fecha, tipo, categoría, descripción, importe)
ROWS = [
    (1, "2026-03-05", "expense", "Ocio", "cine", 12.5),
    (2, "2026-03-01", "income", "Salario", "nómina", 1000.0),
    (3, "2026-03-10", "expense", "Álvaro y amigos", "cena", 40.0),
    (4, "2026-02-20", "expense", "alimentación", None, 40.0),
]


def ids(rows):
    return [r[0] for r in rows]


class SortTests(unittest.TestCase):

    def test_by_id_and_amount(self):
        self.assertEqual(ids(vl.sort_transactions(ROWS, "id")), [1, 2, 3, 4])
        self.assertEqual(ids(vl.sort_transactions(ROWS, "id", True)), [4, 3, 2, 1])
        self.assertEqual(ids(vl.sort_transactions(ROWS, "amount")), [1, 3, 4, 2])

    def test_equal_values_keep_a_stable_order_by_id(self):
        # 3 y 4 tienen el mismo importe
        self.assertEqual(ids(vl.sort_transactions(ROWS, "amount"))[1:3], [3, 4])

    def test_by_date(self):
        self.assertEqual(ids(vl.sort_transactions(ROWS, "date")), [4, 2, 1, 3])

    def test_text_ignores_case_and_accents(self):
        # alimentación < Álvaro < Ocio < Salario
        self.assertEqual(ids(vl.sort_transactions(ROWS, "category")), [4, 3, 1, 2])

    def test_missing_description_sorts_first(self):
        self.assertEqual(vl.sort_transactions(ROWS, "description")[0][0], 4)

    def test_type_sorts_by_visible_label(self):
        # "Gasto" va antes que "Ingreso"
        result = vl.sort_transactions(ROWS, "type")
        self.assertEqual(result[-1][0], 2)

    def test_empty_and_unknown_column(self):
        self.assertEqual(vl.sort_transactions([], "date"), [])
        with self.assertRaises(ValueError):
            vl.sort_transactions(ROWS, "nope")

    def test_original_list_is_not_modified(self):
        original = list(ROWS)
        vl.sort_transactions(ROWS, "amount", True)
        self.assertEqual(ROWS, original)


class SortStateTests(unittest.TestCase):

    def test_new_column_starts_ascending(self):
        self.assertEqual(vl.next_sort(None, "date"), ("date", False))
        self.assertEqual(vl.next_sort(("date", True), "amount"), ("amount", False))

    def test_same_column_toggles(self):
        self.assertEqual(vl.next_sort(("date", False), "date"), ("date", True))
        self.assertEqual(vl.next_sort(("date", True), "date"), ("date", False))

    def test_heading_text(self):
        self.assertEqual(vl.heading_text("date", None), "Fecha")
        self.assertEqual(vl.heading_text("date", ("amount", False)), "Fecha")
        self.assertEqual(vl.heading_text("date", ("date", False)), "Fecha ▲")
        self.assertEqual(vl.heading_text("date", ("date", True)), "Fecha ▼")


class RowTests(unittest.TestCase):

    def test_expense_row(self):
        values, tag = vl.transaction_row(ROWS[0])
        self.assertEqual(values, (1, "2026-03-05", "Gasto", "Ocio", "cine", "12.50 €"))
        self.assertEqual(tag, "expense")

    def test_income_row_and_missing_description(self):
        self.assertEqual(vl.transaction_row(ROWS[1])[1], "income")
        values, _ = vl.transaction_row(ROWS[3])
        self.assertEqual(values[4], "")


class FiltersActiveTests(unittest.TestCase):

    def test_no_filters(self):
        self.assertFalse(vl.filters_active(None))
        self.assertFalse(vl.filters_active({}))
        self.assertFalse(vl.filters_active({
            "transaction_type": "Todos", "category": "Todas",
            "start_date": "", "end_date": "  ", "search_text": ""}))

    def test_each_filter_counts(self):
        base = {"transaction_type": "Todos", "category": "Todas",
                "start_date": "", "end_date": "", "search_text": ""}
        for key, value in (("transaction_type", "Gasto"), ("category", "Ocio"),
                           ("start_date", "2026-01-01"), ("end_date", "2026-12-31"),
                           ("search_text", "cine")):
            with self.subTest(filter=key):
                self.assertTrue(vl.filters_active({**base, key: value}))


class EmptyMessageTests(unittest.TestCase):

    def test_without_filters_has_no_button(self):
        title, message, action = vl.empty_transactions_message(False)
        self.assertIn("Todavía no hay", title)
        self.assertIsNone(action)

    def test_with_filters_offers_to_clear(self):
        title, message, action = vl.empty_transactions_message(True)
        self.assertEqual(action, "Limpiar filtros")


class SaveMessageTests(DatabaseTestCase):

    def test_without_alert(self):
        self.assertEqual(
            vl.save_message(False, None),
            ("El movimiento se ha registrado correctamente.", "info"))
        self.assertEqual(
            vl.save_message(True, None),
            ("Los cambios se han guardado correctamente.", "info"))

    def test_alert_within_budget_is_info(self):
        create_budget("Ocio", "2026-03", 100)
        register_transaction("expense", "Ocio", "", 30, "2026-03-05")
        text, level = vl.save_message(False, check_budget_alert("Ocio", "2026-03-05"))
        self.assertEqual(level, "info")
        self.assertIn("Presupuesto: Te quedan 70.00 € en Ocio", text)

    def test_exceeded_budget_is_a_warning(self):
        create_budget("Ocio", "2026-03", 100)
        register_transaction("expense", "Ocio", "", 130, "2026-03-05")
        text, level = vl.save_message(False, check_budget_alert("Ocio", "2026-03-05"))
        self.assertEqual(level, "warning")
        self.assertIn("Te has pasado 30.00 €", text)


if __name__ == "__main__":
    unittest.main()