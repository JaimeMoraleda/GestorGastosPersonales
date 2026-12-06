import re
import unittest

from theme import colors, palettes, theme_manager

HEX = re.compile(r"#[0-9A-Fa-f]{6}")


def _rgb(value):
    value = "#FFFFFF" if value == "white" else value
    return [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def luminance(value):
    def channel(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in _rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


class PaletteTests(unittest.TestCase):

    def test_both_palettes_define_the_same_names(self):
        self.assertEqual(set(palettes.LIGHT), set(palettes.DARK))

    def test_light_palette_comes_from_colors_module(self):
        for name in ("BACKGROUND", "PRIMARY", "SIDEBAR", "INCOME"):
            self.assertEqual(palettes.LIGHT[name], getattr(colors, name))

    def test_all_values_are_valid_colors(self):
        for palette in (palettes.LIGHT, palettes.DARK):
            for name, value in palette.items():
                with self.subTest(color=name):
                    self.assertTrue(value == "white" or HEX.fullmatch(value), value)

    def test_financial_aliases_are_consistent(self):
        for palette in (palettes.LIGHT, palettes.DARK):
            self.assertEqual(palette["INCOME"], palette["SUCCESS"])
            self.assertEqual(palette["EXPENSE"], palette["DANGER"])
            self.assertEqual(palette["SAVINGS"], palette["PRIMARY"])

    def test_dark_palette_is_really_dark(self):
        self.assertLess(luminance(palettes.DARK["BACKGROUND"]), 0.05)
        self.assertGreater(luminance(palettes.LIGHT["BACKGROUND"]), 0.8)

    def test_text_is_readable_in_both_modes(self):
        """Contraste WCAG: 4.5 es el mínimo para texto normal."""
        for mode, palette in (("light", palettes.LIGHT), ("dark", palettes.DARK)):
            for text, surface, minimum in (
                ("TEXT", "BACKGROUND", 7),
                ("TEXT", "SURFACE", 7),
                ("TEXT_TITLE", "BACKGROUND", 7),
                ("TEXT_MUTED", "SURFACE", 4.5),
                ("SIDEBAR_TEXT", "SIDEBAR", 7),
            ):
                with self.subTest(mode=mode, text=text, surface=surface):
                    self.assertGreaterEqual(
                        contrast(palette[text], palette[surface]), minimum)

    def test_accent_colors_are_visible_on_dark_cards(self):
        for name in ("PRIMARY", "SUCCESS", "DANGER", "WARNING"):
            with self.subTest(color=name):
                self.assertGreaterEqual(
                    contrast(palettes.DARK[name], palettes.DARK["SURFACE"]), 4.5)




class AccentReadabilityTests(unittest.TestCase):

    def test_status_colors_are_readable_as_text_in_both_modes(self):
        for mode, palette in (("light", palettes.LIGHT), ("dark", palettes.DARK)):
            for name in ("SUCCESS", "DANGER", "WARNING_TEXT", "PRIMARY"):
                with self.subTest(mode=mode, color=name):
                    self.assertGreaterEqual(
                        contrast(palette[name], palette["SURFACE"]), 4.5)

    def test_button_text_is_readable_on_every_accent(self):
        for mode, palette in (("light", palettes.LIGHT), ("dark", palettes.DARK)):
            for name in ("PRIMARY", "SUCCESS", "DANGER"):
                with self.subTest(mode=mode, accent=name):
                    self.assertGreaterEqual(
                        contrast(palette["TEXT_ON_ACCENT"], palette[name]), 4.5)


class ThemeManagerTests(unittest.TestCase):

    def setUp(self):
        theme_manager.set_mode("light")

    def tearDown(self):
        theme_manager.set_mode("light")

    def test_default_is_light(self):
        self.assertEqual(theme_manager.get_mode(), "light")
        self.assertEqual(theme_manager.get_color("BACKGROUND"), colors.BACKGROUND)

    def test_switching_mode_changes_colors(self):
        theme_manager.set_mode("dark")
        self.assertEqual(theme_manager.get_mode(), "dark")
        self.assertEqual(theme_manager.get_color("BACKGROUND"), palettes.DARK["BACKGROUND"])

    def test_toggle(self):
        self.assertEqual(theme_manager.toggle_mode(), "dark")
        self.assertEqual(theme_manager.toggle_mode(), "light")

    def test_invalid_mode(self):
        for bad in ("Dark", "system", "", None):
            with self.subTest(mode=bad):
                with self.assertRaises(ValueError):
                    theme_manager.set_mode(bad)
        self.assertEqual(theme_manager.get_mode(), "light")

    def test_color_pair_is_light_then_dark(self):
        self.assertEqual(
            theme_manager.color_pair("SURFACE"),
            (palettes.LIGHT["SURFACE"], palettes.DARK["SURFACE"]))

    def test_pair_does_not_depend_on_current_mode(self):
        theme_manager.set_mode("dark")
        self.assertEqual(
            theme_manager.color_pair("PRIMARY"),
            (palettes.LIGHT["PRIMARY"], palettes.DARK["PRIMARY"]))

    def test_unknown_color(self):
        with self.assertRaises(KeyError):
            theme_manager.get_color("NO_EXISTE")
        with self.assertRaises(KeyError):
            theme_manager.color_pair("NO_EXISTE")

    def test_color_names_cover_the_palette(self):
        self.assertEqual(set(theme_manager.color_names()), set(palettes.LIGHT))


if __name__ == "__main__":
    unittest.main()