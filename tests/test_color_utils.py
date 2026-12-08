import unittest

from theme import category_colors as cc
from theme import palettes, theme_manager
from theme.color_utils import (
    contrast_ratio,
    ensure_contrast,
    is_valid_hex,
    normalize_hex,
    stable_index,
)

LIGHT_SURFACE = palettes.LIGHT["SURFACE"]
DARK_SURFACE = palettes.DARK["SURFACE"]

# Colores por defecto de las categorías, más casos difíciles
DEFAULT_COLORS = ["#4C78C9", "#2FA37A", "#E0674F", "#E0A030", "#8A6BC0"]
HARD_COLORS = ["#FFFFFF", "#000000", "#FFFF00", "#00FFFF", "#101010", "#F8F8F8", "#7F7F7F"]


class HexTests(unittest.TestCase):

    def test_valid(self):
        for value in ("#4C78C9", "#4c78c9", " #4C78C9 "):
            self.assertTrue(is_valid_hex(value), value)

    def test_invalid(self):
        for value in (None, "", "4C78C9", "#4C78C", "#GGGGGG", "azul", 5, "#4C78C9FF"):
            self.assertFalse(is_valid_hex(value), value)

    def test_normalize(self):
        self.assertEqual(normalize_hex("#4c78c9"), "#4C78C9")
        self.assertEqual(normalize_hex("white"), "#FFFFFF")
        with self.assertRaises(ValueError):
            normalize_hex("rojo")


class ContrastTests(unittest.TestCase):

    def test_known_ratios(self):
        self.assertAlmostEqual(contrast_ratio("#000000", "#FFFFFF"), 21.0, places=1)
        self.assertAlmostEqual(contrast_ratio("#777777", "#777777"), 1.0, places=2)
        self.assertEqual(contrast_ratio("white", "black"), contrast_ratio("#FFFFFF", "#000000"))

    def test_good_color_is_left_untouched(self):
        self.assertEqual(ensure_contrast("#4C78C9", LIGHT_SURFACE), "#4C78C9")
        self.assertEqual(ensure_contrast("#2fa37a", DARK_SURFACE), "#2FA37A")

    def test_amber_is_darkened_on_a_light_surface(self):
        fixed = ensure_contrast("#E0A030", LIGHT_SURFACE)
        self.assertNotEqual(fixed, "#E0A030")
        self.assertGreaterEqual(contrast_ratio(fixed, LIGHT_SURFACE), 3.0)

    def test_every_color_becomes_visible_on_both_surfaces(self):
        for color in DEFAULT_COLORS + HARD_COLORS:
            for surface in (LIGHT_SURFACE, DARK_SURFACE):
                with self.subTest(color=color, surface=surface):
                    fixed = ensure_contrast(color, surface)
                    self.assertRegex(fixed, r"^#[0-9A-F]{6}$")
                    self.assertGreaterEqual(contrast_ratio(fixed, surface), 3.0)

    def test_hue_is_kept_when_adjusting(self):
        fixed = ensure_contrast("#E0A030", LIGHT_SURFACE)
        r, g, b = (int(fixed[i:i + 2], 16) for i in (1, 3, 5))
        self.assertGreater(r, b)          # sigue siendo un tono cálido
        self.assertGreater(g, b)

    def test_invalid_color_raises(self):
        with self.assertRaises(ValueError):
            ensure_contrast("azul", LIGHT_SURFACE)


class StableIndexTests(unittest.TestCase):

    def test_same_name_same_index(self):
        self.assertEqual(stable_index("Ocio", 8), stable_index("Ocio", 8))

    def test_ignores_case_and_spaces_around(self):
        self.assertEqual(stable_index("Ocio", 8), stable_index("  ocio ", 8))

    def test_in_range_and_spread(self):
        names = [f"categoría {i}" for i in range(60)]
        indexes = {stable_index(n, 8) for n in names}
        self.assertTrue(all(0 <= i < 8 for i in indexes))
        self.assertGreater(len(indexes), 4)   # no se amontonan en un solo color

    def test_known_value_does_not_change_between_runs(self):
        # crc32 es determinista (a diferencia de hash(), que cambia en cada
        # ejecución): el color de una categoría sin color no puede variar.
        import zlib
        self.assertEqual(zlib.crc32(b"ocio") % 8, 7)
        self.assertEqual(stable_index("Ocio", 8), 7)

    def test_empty_name(self):
        self.assertEqual(stable_index(None, 8), stable_index("", 8))


class CategoryColorTests(unittest.TestCase):

    def tearDown(self):
        theme_manager.set_mode("light")

    def test_stored_color_is_used(self):
        self.assertEqual(cc.base_color("Ocio", "#4c78c9"), "#4C78C9")

    def test_missing_or_invalid_color_falls_back_to_the_palette(self):
        for stored in (None, "", "   ", "azul", "#12"):
            with self.subTest(stored=stored):
                self.assertIn(cc.base_color("Ocio", stored), cc.SERIES_LIGHT)

    def test_fallback_is_stable_per_category(self):
        self.assertEqual(cc.base_color("Ocio", None), cc.base_color(" OCIO ", ""))

    def test_color_is_readable_in_both_modes(self):
        for color in DEFAULT_COLORS + HARD_COLORS + [None, ""]:
            for mode, surface in (("light", LIGHT_SURFACE), ("dark", DARK_SURFACE)):
                with self.subTest(color=color, mode=mode):
                    result = cc.category_color("Prueba", color, mode)
                    self.assertGreaterEqual(contrast_ratio(result, surface), 3.0)

    def test_mode_defaults_to_the_active_one(self):
        theme_manager.set_mode("dark")
        self.assertEqual(
            cc.category_color("Ocio", "#E0A030"),
            cc.category_color("Ocio", "#E0A030", "dark"))
        theme_manager.set_mode("light")
        self.assertEqual(
            cc.category_color("Ocio", "#E0A030"),
            cc.category_color("Ocio", "#E0A030", "light"))

    def test_pair_is_light_then_dark(self):
        light, dark = cc.category_color_pair("Ocio", "#E0A030")
        self.assertEqual(light, cc.category_color("Ocio", "#E0A030", "light"))
        self.assertEqual(dark, cc.category_color("Ocio", "#E0A030", "dark"))
        self.assertNotEqual(light, dark)   # el ámbar se oscurece en claro y no en oscuro


if __name__ == "__main__":
    unittest.main()