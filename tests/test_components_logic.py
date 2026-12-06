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



class StatusTextColorTests(unittest.TestCase):

    def test_text_colors_exist_in_the_theme(self):
        for status in ("ok", "warning", "exceeded"):
            with self.subTest(status=status):
                self.assertIn(
                    logic.status_text_color_name(status),
                    theme_manager.color_names())

    def test_warning_text_is_not_the_bar_color(self):
        # el ámbar de relleno no se puede leer como texto
        self.assertNotEqual(
            logic.status_color_name("warning"),
            logic.status_text_color_name("warning"))

    def test_unknown_status(self):
        self.assertEqual(logic.status_text_color_name("???"), "TEXT_MUTED")




class FormatAmountTests(unittest.TestCase):

    def test_format(self):
        self.assertEqual(logic.format_amount(12.5), "12.50 €")
        self.assertEqual(logic.format_amount(1234.56), "1234.56 €")
        self.assertEqual(logic.format_amount(-30.5), "-30.50 €")

    def test_no_negative_zero(self):
        self.assertEqual(logic.format_amount(-0.0), "0.00 €")
        self.assertEqual(logic.format_amount(-0.001), "0.00 €")

class BudgetDetailTests(unittest.TestCase):

    def test_within_budget(self):
        item = {"spent": 90.0, "budget": 300.0, "remaining": 210.0,
                "excess": 0.0, "percent": 30.0, "status": "ok"}
        self.assertEqual(
            logic.budget_detail(item),
            "90.00 € de 300.00 €  ·  quedan 210.00 €  (30%)")

    def test_exceeded(self):
        item = {"spent": 130.0, "budget": 100.0, "remaining": 0.0,
                "excess": 30.0, "percent": 130.0, "status": "exceeded"}
        self.assertEqual(
            logic.budget_detail(item),
            "130.00 € de 100.00 €  ·  te has pasado 30.00 €  (130%)")


if __name__ == "__main__":
    unittest.main()