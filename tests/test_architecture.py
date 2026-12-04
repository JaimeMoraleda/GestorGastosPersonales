import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_IN_UI = {"database", "sqlite3"}


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])

    return modules


class ArchitectureTests(unittest.TestCase):
    """ui/ pide datos a services/; nunca toca la base de datos."""

    def test_ui_does_not_import_database(self):
        files = sorted((ROOT / "ui").rglob("*.py"))
        self.assertGreater(len(files), 3)

        for path in files:
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(
                    imported_modules(path) & FORBIDDEN_IN_UI, set())

    def test_visualization_does_not_import_database(self):
        for path in sorted((ROOT / "visualization").rglob("*.py")):
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(
                    imported_modules(path) & FORBIDDEN_IN_UI, set())

    def test_old_gui_module_is_gone(self):
        self.assertFalse((ROOT / "gui.py").exists())
        self.assertTrue((ROOT / "ui" / "main_window.py").exists())