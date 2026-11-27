from database import db
from services.expense_manager import register_transaction
from services.statistics import (
    compare_months, get_available_months, get_monthly_series, get_monthly_summary,
)
from services.validators import current_month
from tests.base import DatabaseTestCase


class StatisticsTests(DatabaseTestCase):

    def setUp(self):
        super().setUp()
        register_transaction("income", "Salario", "", 1000, "2026-02-01")
        register_transaction("expense", "Ocio", "", 100, "2026-02-10")
        register_transaction("expense", "Vivienda", "", 400, "2026-02-11")

        register_transaction("income", "Salario", "", 1000, "2026-03-01")
        register_transaction("expense", "Ocio", "", 250, "2026-03-10")
        register_transaction("expense", "Vivienda", "", 400, "2026-03-11")
        register_transaction("expense", "Salud", "", 50, "2026-03-12")

    def test_monthly_summary(self):
        s = get_monthly_summary("2026-03")
        self.assertEqual((s["income"], s["expenses"], s["savings"]), (1000.0, 700.0, 300.0))
        self.assertEqual(s["savings_rate"], 30.0)
        self.assertEqual(s["by_category"][0], ("Vivienda", 400.0))

    def test_empty_month(self):
        s = get_monthly_summary("2025-01")
        self.assertFalse(s["has_data"])
        self.assertEqual((s["income"], s["expenses"], s["savings"]), (0.0, 0.0, 0.0))
        self.assertIsNone(s["savings_rate"])

    def test_negative_savings(self):
        register_transaction("expense", "Ocio", "", 5000, "2026-04-01")
        s = get_monthly_summary("2026-04")
        self.assertEqual(s["savings"], -5000.0)

    def test_compare_months(self):
        c = compare_months("2026-02", "2026-03")
        self.assertEqual(c["totals"]["expenses"]["diff"], 200.0)
        self.assertEqual(c["totals"]["expenses"]["pct"], 40.0)
        self.assertEqual(c["totals"]["savings"]["diff"], -200.0)
        self.assertEqual(c["totals"]["income"]["diff"], 0.0)

        cats = {i["category"]: i for i in c["categories"]}
        self.assertEqual(cats["Ocio"]["diff"], 150.0)
        self.assertEqual(cats["Ocio"]["pct"], 150.0)
        self.assertEqual(cats["Salud"]["a"], 0.0)
        self.assertIsNone(cats["Salud"]["pct"])
        self.assertEqual(c["categories"][0]["category"], "Ocio")

    def test_compare_with_empty_month_does_not_crash(self):
        c = compare_months("2025-01", "2026-03")
        self.assertIsNone(c["totals"]["expenses"]["pct"])
        self.assertIn("No hay movimientos", c["insights"][0])

    def test_compare_two_empty_months(self):
        c = compare_months("2025-01", "2025-02")
        self.assertEqual(c["categories"], [])
        self.assertIn("No hay movimientos", c["insights"][0])

    def test_insights_text(self):
        text = " ".join(compare_months("2026-02", "2026-03")["insights"])
        self.assertIn("200.00 € más", text)
        self.assertIn("Ocio", text)
        self.assertIn("empeorado", text)

    def test_same_month(self):
        c = compare_months("2026-03", "2026-03")
        self.assertEqual(c["totals"]["expenses"]["diff"], 0.0)
        self.assertIn("lo mismo", c["insights"][0])

    def test_series_fills_gaps_and_crosses_year(self):
        register_transaction("expense", "Ocio", "", 10, "2025-12-15")
        series = get_monthly_series("2026-03", 4)
        self.assertEqual([m["month"] for m in series],
                         ["2025-12", "2026-01", "2026-02", "2026-03"])
        self.assertEqual(series[0]["expenses"], 10.0)
        self.assertEqual(series[1]["expenses"], 0.0)
        self.assertEqual(series[3]["savings"], 300.0)

    def test_series_validation(self):
        with self.assertRaises(ValueError):
            get_monthly_series("2026-03", 0)
        with self.assertRaises(ValueError):
            get_monthly_series("mal", 3)
        self.assertEqual(len(get_monthly_series(months=6)), 6)

    def test_available_months(self):
        months = get_available_months()
        self.assertIn("2026-03", months)
        self.assertIn(current_month(), months)
        self.assertEqual(months, sorted(months, reverse=True))


class LegacyMigrationTests(DatabaseTestCase):

    def test_unpadded_dates_are_fixed_on_startup(self):
        connection = db.connect()
        connection.execute(
            "INSERT INTO transactions (date,type,category,description,amount)"
            " VALUES ('2026-3-5','expense','Ocio','',10)")
        connection.execute(
            "INSERT INTO budgets (category,month,amount) VALUES ('Ocio','2026-3',50)")
        connection.commit()
        connection.close()

        db.initialize_database()

        self.assertEqual(db.get_transactions()[0][1], "2026-03-05")
        self.assertEqual(db.get_budgets()[0][2], "2026-03")
        self.assertEqual(get_monthly_summary("2026-03")["expenses"], 10.0)
