import re
import unittest
from pathlib import Path

from theme import colors, typography

ROOT = Path(__file__).resolve().parent.parent

# Archivos de interfaz que no pueden escribir colores ni fuentes a mano
UI_FILES = [ROOT / "gui.py"] + sorted(
    list((ROOT / "ui").rglob("*.py")) + list((ROOT / "visualization").rglob("*.py"))
)


class ThemeDefinitionTests(unittest.TestCase):

    def test_colors_are_valid(self):
        names = [n for n in dir(colors) if n.isupper()]
        self.assertGreater(len(names), 10)
        for name in names:
            value = getattr(colors, name)
            with self.subTest(color=name):
                self.assertTrue(
                    value in ("white", "black") or re.fullmatch(r"#[0-9A-Fa-f]{6}", value),
                    value)

    def test_fonts_are_family_size_weight(self):
        names = [n for n in dir(typography) if n.isupper() and n != "FONT_FAMILY"]
        self.assertGreater(len(names), 5)
        for name in names:
            font = getattr(typography, name)
            with self.subTest(font=name):
                self.assertEqual(font[0], typography.FONT_FAMILY)
                self.assertIsInstance(font[1], int)


class NoHardcodedStyleTests(unittest.TestCase):
    """La interfaz debe usar theme/, no colores ni fuentes escritos a mano."""

    def test_no_hex_colors_in_ui(self):
        for path in UI_FILES:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertEqual(re.findall(r'"#[0-9A-Fa-f]{6}"', text), [])

    def test_no_font_tuples_in_ui(self):
        for path in UI_FILES:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn('"Segoe UI"', text)

    def test_no_literal_white_in_ui(self):
        for path in UI_FILES:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertEqual(
                    re.findall(r'\b(?:bg|fg|background|fieldbackground|fill)="white"', text),
                    [])