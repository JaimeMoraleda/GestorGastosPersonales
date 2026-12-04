import unittest

from theme import theme_manager
from ui.components import logic


class ProgressFractionTests(unittest.TestCase):

    def test_normal_values(self):
        self.assertEqual(logic.progress_fraction(0), 0.0)
        self.assertEqual(logic.progress_fraction(50), 0.5)
        self.assertEqual(logic.progress_fraction(100), 1.0)

    def test_over_100_is_clamped(self):
        self.assertEqual(logic.progress_fraction(250), 1.0)

    def test_invalid_values_give_empty_bar(self):
        for bad in (None, float("nan"), -10):
            with self.subTest(value=bad):
                self.assertEqual(logic.progress_fraction(bad), 0.0)


class StatusTests(unittest.TestCase):

    def test_status_colors_exist_in_the_theme(self):
        for status in ("ok", "warning", "exceeded"):
            with self.subTest(status=status):
                name = logic.status_color_name(status)
                self.assertIn(name, theme_manager.color_names())

    def test_unknown_status_falls_back(self):
        self.assertEqual(logic.status_color_name("???"), "PRIMARY")
        self.assertEqual(logic.status_text("???"), "")

    def test_texts(self):
        self.assertEqual(logic.status_text("exceeded"), "Excedido")


class FormatAmountTests(unittest.TestCase):

    def test_format(self):
        self.assertEqual(logic.format_amount(12.5), "12.50 €")
        self.assertEqual(logic.format_amount(1234.56), "1234.56 €")
        self.assertEqual(logic.format_amount(-30.5), "-30.50 €")

    def test_no_negative_zero(self):
        self.assertEqual(logic.format_amount(-0.0), "0.00 €")
        self.assertEqual(logic.format_amount(-0.001), "0.00 €")


if __name__ == "__main__":
    unittest.main()