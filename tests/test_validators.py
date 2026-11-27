import unittest

from services import validators as v


class AmountTests(unittest.TestCase):

    def test_valid_formats(self):
        self.assertEqual(v.parse_amount("12,50"), 12.5)
        self.assertEqual(v.parse_amount("12.50"), 12.5)
        self.assertEqual(v.parse_amount("1.234,56"), 1234.56)
        self.assertEqual(v.parse_amount("1,234.56"), 1234.56)
        self.assertEqual(v.parse_amount(" 5 € "), 5.0)
        self.assertEqual(v.parse_amount(7), 7.0)

    def test_rounds_to_two_decimals(self):
        self.assertEqual(v.parse_amount("10.456"), 10.46)

    def test_rejects_invalid(self):
        for bad in ["", "   ", "abc", "nan", "NaN", "inf", "-inf", "0", "-5",
                    "0.001", None, True, float("nan"), float("inf"),
                    "1e30", "12,5,5"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    v.parse_amount(bad)


class DateTests(unittest.TestCase):

    def test_normalizes_unpadded_dates(self):
        self.assertEqual(v.parse_date("2026-1-5"), "2026-01-05")

    def test_rejects_invalid(self):
        for bad in ["", None, "2026-02-30", "2026-13-01", "15/03/2026",
                    "hoy", "0001-01-01", "3000-01-01"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    v.parse_date(bad)

    def test_leap_day(self):
        self.assertEqual(v.parse_date("2028-02-29"), "2028-02-29")
        with self.assertRaises(ValueError):
            v.parse_date("2027-02-29")


class MonthTests(unittest.TestCase):

    def test_normalizes(self):
        self.assertEqual(v.parse_month("2026-3"), "2026-03")

    def test_rejects_invalid(self):
        for bad in ["", None, "2026-13", "2026", "marzo", "2026-00"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    v.parse_month(bad)

    def test_shift_month_crosses_years(self):
        self.assertEqual(v.shift_month("2026-01", -1), "2025-12")
        self.assertEqual(v.shift_month("2026-12", 1), "2027-01")
        self.assertEqual(v.shift_month("2026-03", -15), "2024-12")

    def test_label(self):
        self.assertEqual(v.month_label("2026-03"), "marzo 2026")


class TextTests(unittest.TestCase):

    def test_category_cleaning(self):
        self.assertEqual(v.clean_category("  Ocio   y  cine "), "Ocio y cine")

    def test_category_rejects(self):
        for bad in ["", "   ", None, 5, "x" * 51]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    v.clean_category(bad)

    def test_description(self):
        self.assertEqual(v.clean_description(None), "")
        self.assertEqual(v.clean_description("  hola "), "hola")
        with self.assertRaises(ValueError):
            v.clean_description("x" * 201)

    def test_type(self):
        self.assertEqual(v.parse_transaction_type("Gasto"), "expense")
        self.assertEqual(v.parse_transaction_type("income"), "income")
        with self.assertRaises(ValueError):
            v.parse_transaction_type("otro")

    def test_id(self):
        self.assertEqual(v.parse_id("3"), 3)
        for bad in [0, -1, "x", None, True, 2.5]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    v.parse_id(bad)


if __name__ == "__main__":
    unittest.main()
