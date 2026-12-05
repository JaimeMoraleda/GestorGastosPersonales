import unittest

from services.budget_manager import create_budget, get_budget_summary
from services.expense_manager import register_transaction
from services.statistics import compare_months
from tests.base import DatabaseTestCase
from ui import view_logic as vl


class ReadMonthTests(unittest.TestCase):

    def test_valid_and_normalized(self):
        self.assertEqual(vl.read_month("2026-11"), "2026-11")
        self.assertEqual(vl.read_month(" 2026-3 "), "2026-03")

    def test_invalid(self):
        for bad in ("", "   ", "marzo", "2026-13", "2026", None, "3000-01"):
            with self.subTest(value=bad):
                self.assertIsNone(vl.read_month(bad))


class BudgetPresentationTests(DatabaseTestCase):

    def test_without_budgets(self):
        summary = get_budget_summary("2026-03")
        self.assertEqual(vl.remaining_card(summary["total"]), ("RESTANTE", 0.0, "SUCCESS"))
        self.assertEqual(vl.summary_alert(summary), ("", "TEXT"))

    def test_within_budget(self):
        create_budget("Ocio", "2026-03", 100)
        register_transaction("expense", "Ocio", "", 40, "2026-03-05")
        summary = get_budget_summary("2026-03")
        self.assertEqual(vl.remaining_card(summary["total"]), ("RESTANTE", 60.0, "SUCCESS"))
        text, color = vl.summary_alert(summary)
        self.assertEqual(color, "SUCCESS")
        self.assertIn("Ningún presupuesto excedido", text)

    def test_exceeded(self):
        create_budget("Ocio", "2026-03", 100)
        create_budget("Salud", "2026-03", 50)
        register_transaction("expense", "Ocio", "", 130, "2026-03-05")
        register_transaction("expense", "Salud", "", 10, "2026-03-05")
        summary = get_budget_summary("2026-03")
        # total: 150 presupuestado, 140 gastado -> sobra 10, aunque Ocio se pasa
        self.assertEqual(vl.remaining_card(summary["total"]), ("RESTANTE", 10.0, "SUCCESS"))
        text, color = vl.summary_alert(summary)
        self.assertEqual(color, "DANGER")
        self.assertEqual(text, "⚠ Presupuestos excedidos: Ocio")

    def test_total_excess(self):
        create_budget("Ocio", "2026-03", 100)
        register_transaction("expense", "Ocio", "", 130, "2026-03-05")
        summary = get_budget_summary("2026-03")
        self.assertEqual(vl.remaining_card(summary["total"]), ("EXCESO", 30.0, "DANGER"))

    def test_remaining_text(self):
        self.assertEqual(vl.remaining_text({"status": "exceeded", "excess": 30.0, "remaining": 0.0}), "-30.00 €")
        self.assertEqual(vl.remaining_text({"status": "ok", "excess": 0.0, "remaining": 70.0}), "70.00 €")


class ComparisonRowsTests(DatabaseTestCase):

    def setUp(self):
        super().setUp()
        register_transaction("income", "Salario", "", 1000, "2026-02-01")
        register_transaction("expense", "Ocio", "", 100, "2026-02-10")
        register_transaction("income", "Salario", "", 1000, "2026-03-01")
        register_transaction("expense", "Ocio", "", 250, "2026-03-10")
        register_transaction("expense", "Salud", "", 50, "2026-03-12")

    def test_structure(self):
        rows = vl.comparison_rows(compare_months("2026-02", "2026-03"))
        names = [values[0] for values, tags in rows]
        self.assertEqual(names[:4], ["Ingresos", "Gastos", "Ahorro", "Tasa de ahorro"])
        self.assertTrue(all(len(values) == 5 for values, tags in rows))

    def test_formats_and_colors(self):
        rows = dict((v[0], (v, t)) for v, t in vl.comparison_rows(compare_months("2026-02", "2026-03")))
        values, tags = rows["Gastos"]
        self.assertEqual(values[1:], ("100.00 €", "300.00 €", "+200.00 €", "+200.0%"))
        self.assertIn("bad", tags)          # gastar más es malo
        values, tags = rows["Ingresos"]
        self.assertEqual(values[3], "+0.00 €")
        self.assertNotIn("good", tags)      # sin cambio no se colorea
        values, tags = rows["Ahorro"]
        self.assertIn("bad", tags)          # ahorrar menos es malo

    def test_category_rows(self):
        rows = vl.comparison_rows(compare_months("2026-02", "2026-03"))
        category = {v[0].strip(): (v, t) for v, t in rows if v[0].startswith("   ")}
        values, tags = category["Gasto en Salud"]
        self.assertEqual(values[4], "—")    # sin base de comparación
        self.assertEqual(tags, ("bad",))

    def test_max_categories(self):
        rows = vl.comparison_rows(compare_months("2026-02", "2026-03"), max_categories=1)
        self.assertEqual(len([r for r in rows if r[0][0].startswith("   ")]), 1)

    def test_empty_months(self):
        rows = vl.comparison_rows(compare_months("2020-01", "2020-02"))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[3][0], ("Tasa de ahorro", "—", "—", "", ""))
        self.assertEqual(rows[0][1], ("total",))


if __name__ == "__main__":
    unittest.main() 