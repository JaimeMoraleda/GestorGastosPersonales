from services.budget_manager import create_budget, find_budget, get_monthly_budgets
from services.expense_manager import (
    find_transaction, register_transaction, remove_transaction,
)
from services.statistics import summarize_transactions
from services.transaction_filters import filter_transactions
from tests.base import DatabaseTestCase


class ServicesUsedByTheUiTests(DatabaseTestCase):

    def test_find_and_remove_transaction(self):
        tid = register_transaction("expense", "Ocio", "cine", 10, "2026-03-01")
        self.assertEqual(find_transaction(tid)[3], "Ocio")

        remove_transaction(tid)
        self.assertIsNone(find_transaction(tid))

    def test_remove_missing_transaction_raises(self):
        for bad in (999, 0, "x", None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    remove_transaction(bad)

    def test_find_transaction_rejects_bad_ids(self):
        with self.assertRaises(ValueError):
            find_transaction("abc")
        self.assertIsNone(find_transaction(999))

    def test_find_budget(self):
        create_budget("Ocio", "2026-03", 50)
        budget_id = get_monthly_budgets("2026-03")[0][0]
        self.assertEqual(find_budget(budget_id)[1:], ("Ocio", "2026-03", 50.0))
        self.assertIsNone(find_budget(999))
        with self.assertRaises(ValueError):
            find_budget(0)

    def test_summarize_transactions_is_exact(self):
        for _ in range(10):
            register_transaction("expense", "Ocio", "", "0.10", "2026-03-01")
        register_transaction("income", "Salario", "", "1234.56", "2026-03-01")

        totals = summarize_transactions(filter_transactions())
        self.assertEqual(totals["expenses"], 1.0)
        self.assertEqual(totals["income"], 1234.56)
        self.assertEqual(totals["balance"], 1233.56)

    def test_summarize_empty_and_filtered(self):
        self.assertEqual(
            summarize_transactions([]),
            {"income": 0.0, "expenses": 0.0, "balance": 0.0})

        register_transaction("income", "Salario", "", 100, "2026-03-01")
        register_transaction("expense", "Ocio", "", 30, "2026-04-01")
        filtered = filter_transactions(start_date="2026-04-01")
        self.assertEqual(summarize_transactions(filtered)["balance"], -30.0)

    def test_filter_without_arguments_returns_everything(self):
        register_transaction("income", "Salario", "", 100, "2026-03-01")
        register_transaction("expense", "Ocio", "", 30, "2026-04-01")
        self.assertEqual(len(filter_transactions()), 2)


class OverviewTests(DatabaseTestCase):

    def test_overview_without_data(self):
        from services.statistics import get_overview_data
        self.assertFalse(get_overview_data()["has_data"])

    def test_overview_with_data(self):
        from services.statistics import get_overview_data
        register_transaction("income", "Salario", "", 1000, "2026-03-01")
        register_transaction("expense", "Ocio", "", 30, "2026-03-02")
        register_transaction("expense", "Salud", "", 70, "2026-03-03")

        data = get_overview_data()
        self.assertTrue(data["has_data"])
        self.assertEqual((data["income"], data["expenses"]), (1000.0, 100.0))
        self.assertEqual(data["expenses_by_category"][0], ("Salud", 70.0))