import unittest
from datetime import date

from utils.date_utils import (
    MAX_OCCURRENCES, add_months, days_in_month, occurrence, occurrences,
)


class AddMonthsTests(unittest.TestCase):

    def test_simple(self):
        self.assertEqual(add_months(date(2026, 1, 15), 1), date(2026, 2, 15))

    def test_clamps_to_the_last_day(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2028, 1, 31), 1), date(2028, 2, 29))   # bisiesto
        self.assertEqual(add_months(date(2026, 3, 31), 1), date(2026, 4, 30))

    def test_crosses_years_both_ways(self):
        self.assertEqual(add_months(date(2026, 11, 10), 3), date(2027, 2, 10))
        self.assertEqual(add_months(date(2026, 1, 10), -2), date(2025, 11, 10))
        self.assertEqual(add_months(date(2026, 12, 31), 12), date(2027, 12, 31))

    def test_fixed_day(self):
        self.assertEqual(add_months(date(2026, 2, 28), 1, day=31), date(2026, 3, 31))

    def test_days_in_month(self):
        self.assertEqual(days_in_month(2026, 2), 28)
        self.assertEqual(days_in_month(2028, 2), 29)
        self.assertEqual(days_in_month(2026, 12), 31)


class OccurrenceTests(unittest.TestCase):

    def test_weekly(self):
        start = date(2026, 3, 2)
        self.assertEqual(occurrence(start, "weekly", 0), start)
        self.assertEqual(occurrence(start, "weekly", 3), date(2026, 3, 23))

    def test_monthly_keeps_the_anchor_day(self):
        """El día 31 cae el 28 de febrero y VUELVE al 31 en marzo."""
        start = date(2026, 1, 31)
        self.assertEqual(
            [occurrence(start, "monthly", n) for n in range(5)],
            [date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31),
             date(2026, 4, 30), date(2026, 5, 31)])

    def test_yearly_leap_day(self):
        start = date(2028, 2, 29)
        self.assertEqual(occurrence(start, "yearly", 1), date(2029, 2, 28))
        self.assertEqual(occurrence(start, "yearly", 4), date(2032, 2, 29))

    def test_invalid_frequency(self):
        with self.assertRaises(ValueError):
            occurrence(date(2026, 1, 1), "daily", 1)


class OccurrencesTests(unittest.TestCase):

    def test_until_is_inclusive(self):
        result = occurrences(date(2026, 1, 1), "monthly", date(2026, 3, 1))
        self.assertEqual(result, [date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1)])

    def test_nothing_before_the_start(self):
        self.assertEqual(occurrences(date(2026, 6, 1), "monthly", date(2026, 5, 1)), [])

    def test_end_date_limits(self):
        result = occurrences(date(2026, 1, 1), "monthly", date(2026, 12, 1), end=date(2026, 3, 15))
        self.assertEqual(result, [date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1)])

    def test_after_is_exclusive(self):
        result = occurrences(date(2026, 1, 1), "monthly", date(2026, 5, 1), after=date(2026, 2, 1))
        self.assertEqual(result, [date(2026, 3, 1), date(2026, 4, 1), date(2026, 5, 1)])

    def test_after_never_skips_a_date_for_any_frequency(self):
        """El atajo de `after` debe dar lo mismo que calcularlo todo."""
        starts = [date(2020, 1, 31), date(2020, 2, 29), date(2019, 12, 30), date(2021, 7, 1)]
        for start in starts:
            for frequency in ("weekly", "monthly", "yearly"):
                everything = occurrences(start, frequency, date(2026, 12, 31))
                for after in (date(2020, 3, 1), date(2022, 6, 15), date(2026, 1, 1), date(2026, 12, 30)):
                    with self.subTest(start=start, frequency=frequency, after=after):
                        expected = [d for d in everything if d > after]
                        self.assertEqual(
                            occurrences(start, frequency, date(2026, 12, 31), after=after),
                            expected)

    def test_very_old_rule_still_finds_recent_dates(self):
        """Una regla semanal desde 1900 tiene más de 6000 fechas: no se pierde
        la actual por el tope de seguridad."""
        result = occurrences(date(1900, 1, 1), "weekly", date(2026, 12, 9), after=date(2026, 11, 1))
        self.assertGreaterEqual(len(result), 5)
        self.assertTrue(all(date(2026, 11, 1) < d <= date(2026, 12, 9) for d in result))
        self.assertTrue(all((b - a).days == 7 for a, b in zip(result, result[1:])))

    def test_safety_cap(self):
        result = occurrences(date(1900, 1, 1), "weekly", date(2100, 1, 1))
        self.assertEqual(len(result), MAX_OCCURRENCES)

    def test_end_of_calendar_does_not_crash(self):
        result = occurrences(date(9998, 12, 1), "monthly", date(9999, 12, 31))
        self.assertEqual(result[-1], date(9999, 12, 1))


if __name__ == "__main__":
    unittest.main()