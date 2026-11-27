from database import db
from services.budget_manager import (
    STATUS_EXCEEDED, STATUS_OK, STATUS_WARNING,
    check_budget_alert, copy_budgets, create_budget, describe_status,
    edit_budget, get_budget_status, get_budget_summary,
    get_monthly_budgets, remove_budget,
)
from services.expense_manager import register_transaction
from tests.base import DatabaseTestCase

MONTH = "2026-03"


def spend(category, amount, day="2026-03-10"):
    register_transaction("expense", category, "", amount, day)


class BudgetCrudTests(DatabaseTestCase):

    def test_create_read_edit_delete(self):
        create_budget("Ocio", MONTH, 300)
        budget = get_monthly_budgets(MONTH)[0]
        self.assertEqual(budget[1:], ("Ocio", MONTH, 300.0))

        edit_budget(budget[0], "Ocio", MONTH, "450,50")
        self.assertEqual(get_monthly_budgets(MONTH)[0][3], 450.5)

        remove_budget(budget[0])
        self.assertEqual(get_monthly_budgets(MONTH), [])

    def test_can_budget_default_category_without_expenses(self):
        create_budget("Transporte", MONTH, 50)
        self.assertEqual(len(get_monthly_budgets(MONTH)), 1)

    def test_unknown_category_rejected(self):
        with self.assertRaises(ValueError):
            create_budget("Inventada", MONTH, 50)

    def test_income_category_rejected(self):
        register_transaction("income", "Freelance", "", 100, "2026-03-01")
        with self.assertRaises(ValueError):
            create_budget("Freelance", MONTH, 50)

    def test_category_from_existing_expense_allowed(self):
        spend("Mascotas", 10)
        create_budget("mascotas", MONTH, 50)
        self.assertEqual(get_monthly_budgets(MONTH)[0][1], "Mascotas")

    def test_invalid_values(self):
        for category, month, amount in [
            ("Ocio", "2026-13", 10), ("Ocio", "marzo", 10), ("Ocio", None, 10),
            ("Ocio", MONTH, 0), ("Ocio", MONTH, -5), ("Ocio", MONTH, "abc"),
            ("Ocio", MONTH, float("nan")), ("Ocio", MONTH, float("inf")),
            ("", MONTH, 10), (None, MONTH, 10), (5, MONTH, 10),
        ]:
            with self.subTest(category=category, month=month, amount=amount):
                with self.assertRaises(ValueError):
                    create_budget(category, month, amount)
        self.assertEqual(db.get_budgets(), [])

    def test_month_is_normalized(self):
        create_budget("Ocio", "2026-3", 10)
        self.assertEqual(get_monthly_budgets("2026-03")[0][2], "2026-03")

    def test_duplicate_is_rejected_not_overwritten(self):
        create_budget("Ocio", MONTH, 100)
        with self.assertRaises(ValueError):
            create_budget("ocio", MONTH, 200)
        self.assertEqual(get_monthly_budgets(MONTH)[0][3], 100.0)

    def test_edit_into_existing_budget_gives_friendly_error(self):
        create_budget("Ocio", MONTH, 100)
        create_budget("Salud", MONTH, 50)
        salud_id = [b for b in get_monthly_budgets(MONTH) if b[1] == "Salud"][0][0]
        with self.assertRaises(ValueError) as ctx:
            edit_budget(salud_id, "Ocio", MONTH, 50)
        self.assertIn("Ya existe", str(ctx.exception))

    def test_edit_and_remove_missing(self):
        with self.assertRaises(ValueError):
            edit_budget(999, "Ocio", MONTH, 10)
        with self.assertRaises(ValueError):
            remove_budget(999)
        with self.assertRaises(ValueError):
            remove_budget(0)
        with self.assertRaises(ValueError):
            remove_budget(True)

    def test_edit_can_keep_same_key(self):
        create_budget("Ocio", MONTH, 100)
        bid = get_monthly_budgets(MONTH)[0][0]
        edit_budget(bid, "Ocio", MONTH, 120)
        self.assertEqual(get_monthly_budgets(MONTH)[0][3], 120.0)

    def test_copy_budgets(self):
        create_budget("Ocio", "2026-02", 100)
        create_budget("Salud", "2026-02", 50)
        create_budget("Ocio", MONTH, 999)
        self.assertEqual(copy_budgets("2026-02", MONTH), 1)
        by_cat = {b[1]: b[3] for b in get_monthly_budgets(MONTH)}
        self.assertEqual(by_cat, {"Ocio": 999.0, "Salud": 50.0})
        with self.assertRaises(ValueError):
            copy_budgets(MONTH, MONTH)


class BudgetStatusTests(DatabaseTestCase):

    def test_ok_warning_exceeded(self):
        create_budget("Ocio", MONTH, 100)
        create_budget("Salud", MONTH, 100)
        create_budget("Transporte", MONTH, 100)
        spend("Ocio", 30)
        spend("Salud", 85)
        spend("Transporte", 130.5)

        items = {i["category"]: i for i in get_budget_status(MONTH)}

        ocio = items["Ocio"]
        self.assertEqual((ocio["spent"], ocio["remaining"], ocio["excess"]), (30.0, 70.0, 0.0))
        self.assertEqual(ocio["status"], STATUS_OK)

        self.assertEqual(items["Salud"]["status"], STATUS_WARNING)
        self.assertEqual(items["Salud"]["percent"], 85.0)

        bus = items["Transporte"]
        self.assertEqual((bus["remaining"], bus["excess"]), (0.0, 30.5))
        self.assertEqual(bus["status"], STATUS_EXCEEDED)

    def test_exactly_at_limit_is_not_exceeded(self):
        create_budget("Ocio", MONTH, 100)
        spend("Ocio", 100)
        item = get_budget_status(MONTH)[0]
        self.assertEqual(item["status"], STATUS_WARNING)
        self.assertEqual((item["remaining"], item["excess"]), (0.0, 0.0))

    def test_no_spending(self):
        create_budget("Ocio", MONTH, 100)
        item = get_budget_status(MONTH)[0]
        self.assertEqual((item["spent"], item["remaining"], item["percent"]), (0.0, 100.0, 0.0))

    def test_only_counts_expenses_of_that_month(self):
        create_budget("Ocio", MONTH, 100)
        spend("Ocio", 10, "2026-03-01")
        spend("Ocio", 10, "2026-03-31")
        spend("Ocio", 500, "2026-02-28")
        spend("Ocio", 500, "2026-04-01")
        register_transaction("income", "Ocio", "", 999, "2026-03-15")
        self.assertEqual(get_budget_status(MONTH)[0]["spent"], 20.0)

    def test_floating_point_noise_is_removed(self):
        create_budget("Ocio", MONTH, 0.3)
        spend("Ocio", 0.1)
        spend("Ocio", 0.2)
        item = get_budget_status(MONTH)[0]
        self.assertEqual(item["spent"], 0.3)
        self.assertEqual(item["status"], STATUS_WARNING)

    def test_legacy_case_mismatch_is_grouped(self):
        create_budget("Ocio", MONTH, 100)
        db.add_transaction("2026-03-05", "expense", "ocio", "", 10)
        db.add_transaction("2026-03-06", "expense", "OCIO", "", 15)
        self.assertEqual(get_budget_status(MONTH)[0]["spent"], 25.0)

    def test_summary_and_unbudgeted(self):
        create_budget("Ocio", MONTH, 100)
        create_budget("Salud", MONTH, 50)
        spend("Ocio", 120)
        spend("Salud", 10)
        spend("Transporte", 40)

        summary = get_budget_summary(MONTH)
        self.assertEqual(summary["total"]["budget"], 150.0)
        self.assertEqual(summary["total"]["spent"], 130.0)
        self.assertEqual(summary["total"]["remaining"], 20.0)
        self.assertEqual([i["category"] for i in summary["exceeded"]], ["Ocio"])
        self.assertEqual(summary["unbudgeted"], [("Transporte", 40.0)])
        self.assertEqual(summary["unbudgeted_total"], 40.0)

    def test_summary_without_budgets(self):
        spend("Ocio", 10)
        summary = get_budget_summary(MONTH)
        self.assertIsNone(summary["total"])
        self.assertEqual(summary["items"], [])
        self.assertEqual(summary["unbudgeted"], [("Ocio", 10.0)])

    def test_alert_after_expense(self):
        create_budget("Ocio", MONTH, 100)
        spend("Ocio", 130)
        alert = check_budget_alert("ocio", "2026-03-20")
        self.assertEqual(alert["status"], STATUS_EXCEEDED)
        self.assertIn("30.00", describe_status(alert))
        self.assertIsNone(check_budget_alert("Salud", "2026-03-20"))
        self.assertIsNone(check_budget_alert("Ocio", "2026-04-20"))

    def test_status_updates_when_expense_is_edited_or_deleted(self):
        from services.expense_manager import edit_transaction
        create_budget("Ocio", MONTH, 100)
        tid = db.add_transaction("2026-03-05", "expense", "Ocio", "", 150)
        self.assertEqual(get_budget_status(MONTH)[0]["status"], STATUS_EXCEEDED)
        edit_transaction(tid, "expense", "Ocio", "", 20, "2026-03-05")
        self.assertEqual(get_budget_status(MONTH)[0]["status"], STATUS_OK)
        db.delete_transaction(tid)
        self.assertEqual(get_budget_status(MONTH)[0]["spent"], 0.0)

    def test_bad_month(self):
        with self.assertRaises(ValueError):
            get_budget_status("2026-13")
