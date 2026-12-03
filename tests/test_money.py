import unittest

from database import db
from services.budget_manager import create_budget, get_budget_status
from services.expense_manager import register_transaction
from services.validators import parse_amount
from tests.base import DatabaseTestCase
from utils.money_utils import from_cents, to_cents


class MoneyUtilsTests(unittest.TestCase):

    def test_to_cents(self):
        self.assertEqual(to_cents(12.5), 1250)
        self.assertEqual(to_cents("12.50"), 1250)
        self.assertEqual(to_cents(0.1), 10)
        self.assertEqual(to_cents(19.99), 1999)
        self.assertEqual(to_cents(1_000_000_000), 100_000_000_000)

    def test_rounds_half_up_like_a_person(self):
        self.assertEqual(to_cents(2.675), 268)   # con round() daría 2.67
        self.assertEqual(to_cents(10.456), 1046)
        self.assertEqual(to_cents(0.004), 0)

    def test_invalid(self):
        for bad in ["abc", float("nan"), float("inf"), None]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    to_cents(bad)

    def test_roundtrip(self):
        for euros in (0.01, 0.1, 0.29, 12.5, 1234.56, 999999.99):
            self.assertEqual(from_cents(to_cents(euros)), euros)

    def test_parse_amount_uses_half_up(self):
        self.assertEqual(parse_amount("2.675"), 2.68)


class ExactSumTests(DatabaseTestCase):

    def test_ten_times_ten_cents_is_exactly_one_euro(self):
        for _ in range(10):
            register_transaction("expense", "Ocio", "", "0.10", "2026-03-01")

        totals = dict(db.get_summary())
        self.assertEqual(totals["expense"], 1.0)

    def test_budget_at_exact_limit_after_many_small_expenses(self):
        create_budget("Ocio", "2026-03", "0.30")
        register_transaction("expense", "Ocio", "", "0.10", "2026-03-01")
        register_transaction("expense", "Ocio", "", "0.20", "2026-03-02")

        item = get_budget_status("2026-03")[0]
        self.assertEqual(item["spent"], 0.3)
        self.assertEqual(item["excess"], 0.0)

    def test_amounts_are_stored_as_integer_cents(self):
        tid = register_transaction("expense", "Ocio", "", "12.34", "2026-03-01")

        connection = db.connect()
        try:
            raw = connection.execute(
                "SELECT amount_cents FROM transactions WHERE id = ?", (tid,)
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(raw, 1234)
        self.assertIsInstance(raw, int)
        self.assertEqual(db.get_transaction(tid)[5], 12.34)