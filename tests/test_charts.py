import math
import unittest

from services.expense_manager import register_transaction
from services.statistics import (
    compare_months, get_monthly_series, get_overview_data,
)
from tests.base import DatabaseTestCase
from theme import chart_palette, theme_manager
from visualization import chart_data as cd
from theme import palettes
from theme.color_utils import contrast_ratio
from visualization.charts import MAX_GROUPS, _group_colors, build_overview_figure
from visualization.stats_charts import build_comparison_figure


class GroupCategoriesTests(unittest.TestCase):

    def test_few_categories_are_only_sorted(self):
        items = [("Ocio", 10.0), ("Salud", 30.0), ("Vivienda", 20.0)]
        self.assertEqual(cd.group_categories(items, max_items=5),
                         [("Salud", 30.0), ("Vivienda", 20.0), ("Ocio", 10.0)])

    def test_the_rest_is_added_up_exactly(self):
        items = [("A", 50.0), ("B", 40.0), ("C", 0.1), ("D", 0.1), ("E", 0.1)]
        result = cd.group_categories(items, max_items=2)
        self.assertEqual(result, [("A", 50.0), ("B", 40.0), ("Otros", 0.3)])

    def test_exactly_max_items_has_no_other(self):
        items = [("A", 3.0), ("B", 2.0), ("C", 1.0)]
        self.assertEqual(len(cd.group_categories(items, max_items=3)), 3)

    def test_empty(self):
        self.assertEqual(cd.group_categories([]), [])

    def test_total_is_preserved(self):
        items = [(f"c{i}", 1.1 * (i + 1)) for i in range(12)]
        grouped = cd.group_categories(items, max_items=4)
        self.assertEqual(len(grouped), 5)
        self.assertAlmostEqual(sum(a for _, a in grouped), sum(a for _, a in items), places=2)


class SmallHelpersTests(unittest.TestCase):

    def test_percentages(self):
        result = cd.with_percentages([("A", 75.0), ("B", 25.0)])
        self.assertEqual(result, [("A", 75.0, 75.0), ("B", 25.0, 25.0)])

    def test_percentages_with_zero_total(self):
        self.assertEqual(cd.with_percentages([("A", 0.0)]), [("A", 0.0, 0.0)])
        self.assertEqual(cd.with_percentages([]), [])

    def test_short_month(self):
        self.assertEqual(cd.short_month("2026-11"), "nov 26")
        self.assertEqual(cd.short_month("2027-01"), "ene 27")

    def test_has_activity(self):
        empty = [{"month": "2026-01", "income": 0.0, "expenses": 0.0, "savings": 0.0}]
        busy = [{"month": "2026-01", "income": 0.0, "expenses": 5.0, "savings": -5.0}]
        self.assertFalse(cd.has_activity(empty))
        self.assertTrue(cd.has_activity(busy))
        self.assertFalse(cd.has_activity([]))

    def test_line_values_leave_gaps_for_empty_months(self):
        series = [
            {"month": "2026-01", "income": 0.0, "expenses": 0.0, "savings": 0.0},
            {"month": "2026-02", "income": 100.0, "expenses": 40.0, "savings": 60.0},
        ]
        values = cd.line_values(series, "savings")
        self.assertTrue(math.isnan(values[0]))
        self.assertEqual(values[1], 60.0)


class ChartPaletteTests(unittest.TestCase):

    def tearDown(self):
        theme_manager.set_mode("light")

    def test_palettes_have_distinct_valid_colors(self):
        for palette in (chart_palette.SERIES_LIGHT, chart_palette.SERIES_DARK):
            self.assertGreaterEqual(len(palette), 8)
            self.assertEqual(len(set(palette)), len(palette))
            for value in palette:
                self.assertRegex(value, r"^#[0-9A-Fa-f]{6}$")

    def test_series_follow_the_theme_mode(self):
        theme_manager.set_mode("light")
        light = chart_palette.get_series(3)
        theme_manager.set_mode("dark")
        dark = chart_palette.get_series(3)
        self.assertNotEqual(light, dark)

    def test_colors_repeat_when_more_are_needed(self):
        colors = chart_palette.get_series(10)
        self.assertEqual(len(colors), 10)
        self.assertEqual(colors[8], colors[0])



class GroupColorTests(unittest.TestCase):

    def tearDown(self):
        theme_manager.set_mode("light")

    def test_stored_colors_are_used(self):
        groups = [("Ocio", 10.0), ("Salud", 5.0)]
        colors = _group_colors(groups, False, {"ocio": "#4C78C9", "salud": "#8A6BC0"})
        self.assertEqual(colors, ["#4C78C9", "#8A6BC0"])

    def test_rest_gets_a_neutral_color_not_a_category_one(self):
        groups = [("A", 10.0), ("B", 5.0), ("Resto", 1.0)]
        colors = _group_colors(groups, True, {"resto": "#FF0000"})
        self.assertNotEqual(colors[2], "#FF0000")
        self.assertEqual(colors[2], theme_manager.get_color("CHART_REFERENCE"))

    def test_a_real_category_called_resto_is_colored_normally(self):
        groups = [("Resto", 10.0), ("Salud", 5.0)]
        colors = _group_colors(groups, False, {"resto": "#4C78C9"})
        self.assertEqual(colors[0], "#4C78C9")

    def test_every_color_is_visible_in_both_modes(self):
        groups = [(f"Cat {i}", 10.0 - i) for i in range(5)]
        stored = {"cat 0": "#FFFF00", "cat 1": "#101010", "cat 2": "#E0A030"}
        for mode in ("light", "dark"):
            theme_manager.set_mode(mode)
            surface = palettes.DARK["SURFACE"] if mode == "dark" else palettes.LIGHT["SURFACE"]
            for color in _group_colors(groups, False, stored):
                with self.subTest(mode=mode, color=color):
                    self.assertGreaterEqual(contrast_ratio(color, surface), 3.0)

    def test_same_category_same_color_across_charts(self):
        stored = {"ocio": "#4C78C9"}
        first = _group_colors([("Ocio", 9.0), ("X", 1.0)], False, stored)[0]
        second = _group_colors([("Y", 9.0), ("Ocio", 1.0)], False, stored)[1]
        self.assertEqual(first, second)


class OverviewWithColorsTests(DatabaseTestCase):

    def tearDown(self):
        theme_manager.set_mode("light")
        super().tearDown()

    def test_builds_with_custom_colors_and_with_more_than_max_groups(self):
        register_transaction("income", "Salario", "", 3000, "2026-03-01")
        for i in range(MAX_GROUPS + 3):
            register_transaction("expense", f"Gasto {i}", "", 10 + i, "2026-03-10")
        stored = {"gasto 0": "#FFFF00", "gasto 1": "not-a-color", "gasto 2": ""}
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                theme_manager.set_mode(mode)
                figure = build_overview_figure(
                    get_overview_data(), get_monthly_series("2026-03", 12),
                    category_colors=stored)
                self.assertEqual(len(figure.axes), 3)

    def test_aggregate_is_called_resto_so_it_never_clashes_with_otros(self):
        register_transaction("expense", "Otros", "", 500, "2026-03-10")
        for i in range(MAX_GROUPS + 2):
            register_transaction("expense", f"Gasto {i}", "", 10 + i, "2026-03-10")
        figure = build_overview_figure(
            get_overview_data(), get_monthly_series("2026-03", 12))
        labels = [t.get_text() for t in figure.axes[1].get_yticklabels()]
        self.assertIn("Resto", labels)
        self.assertEqual(labels.count("Otros"), 1)      # solo la categoría real




class FigureTests(DatabaseTestCase):
    """Las figuras se construyen sin errores en ambos temas, con y sin datos."""

    def tearDown(self):
        theme_manager.set_mode("light")
        super().tearDown()

    def _data(self):
        register_transaction("income", "Salario", "", 1000, "2026-02-01")
        register_transaction("expense", "Ocio", "", 100, "2026-02-10")
        register_transaction("income", "Salario", "", 1000, "2026-03-01")
        for i, category in enumerate(
            ["Ocio", "Salud", "Vivienda", "Transporte", "Educación",
             "Suscripciones", "Alimentación", "Mascotas", "Regalos"]
        ):
            register_transaction("expense", category, "", 30 + i, "2026-03-10")

    def test_overview_with_data_in_both_modes(self):
        self._data()
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                theme_manager.set_mode(mode)
                figure = build_overview_figure(
                    get_overview_data(), get_monthly_series("2026-03", 12))
                self.assertEqual(len(figure.axes), 3)

    def test_overview_without_data(self):
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                theme_manager.set_mode(mode)
                figure = build_overview_figure(
                    {"has_data": False, "expenses_by_category": [], "income": 0.0, "expenses": 0.0},
                    get_monthly_series("2026-03", 12))
                self.assertEqual(len(figure.axes), 3)

    def test_comparison_in_both_modes(self):
        self._data()
        series = get_monthly_series("2026-03", 12)
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                theme_manager.set_mode(mode)
                figure = build_comparison_figure(compare_months("2026-02", "2026-03"), series)
                self.assertEqual(len(figure.axes), 2)

    def test_comparison_with_empty_months(self):
        figure = build_comparison_figure(
            compare_months("2020-01", "2020-02"), get_monthly_series("2020-02", 6))
        self.assertEqual(len(figure.axes), 2)

    def test_figure_background_follows_the_theme(self):
        theme_manager.set_mode("dark")
        dark = build_comparison_figure(
            compare_months("2020-01", "2020-02"), []).get_facecolor()
        theme_manager.set_mode("light")
        light = build_comparison_figure(
            compare_months("2020-01", "2020-02"), []).get_facecolor()
        self.assertNotEqual(dark, light)


if __name__ == "__main__":
    unittest.main()