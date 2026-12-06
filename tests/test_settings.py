import json
from pathlib import Path

from database import db
from services import settings
from tests.base import DatabaseTestCase


class SettingsTests(DatabaseTestCase):

    def path(self):
        return Path(db.DATABASE_PATH).parent / "settings.json"

    def test_default_is_light(self):
        self.assertEqual(settings.get_theme_mode(), "light")

    def test_mode_is_remembered(self):
        settings.set_theme_mode("dark")
        self.assertEqual(settings.get_theme_mode(), "dark")
        settings.set_theme_mode("light")
        self.assertEqual(settings.get_theme_mode(), "light")

    def test_invalid_mode_is_rejected_and_nothing_is_saved(self):
        for bad in ("Dark", "system", "", None):
            with self.subTest(mode=bad):
                with self.assertRaises(ValueError):
                    settings.set_theme_mode(bad)
        self.assertFalse(self.path().exists())

    def test_corrupt_file_falls_back_to_defaults(self):
        self.path().write_text("{esto no es json", encoding="utf-8")
        self.assertEqual(settings.get_theme_mode(), "light")

    def test_unexpected_content_falls_back_to_defaults(self):
        for content in ("[1, 2, 3]", '"hola"', "null", '{"theme": "rojo"}'):
            with self.subTest(content=content):
                self.path().write_text(content, encoding="utf-8")
                self.assertEqual(settings.get_theme_mode(), "light")

    def test_other_settings_are_preserved(self):
        self.path().write_text(json.dumps({"theme": "light", "futuro": 42}), encoding="utf-8")
        settings.set_theme_mode("dark")
        saved = json.loads(self.path().read_text(encoding="utf-8"))
        self.assertEqual(saved, {"theme": "dark", "futuro": 42})

    def test_no_temporary_file_is_left_behind(self):
        settings.set_theme_mode("dark")
        self.assertEqual(
            sorted(p.name for p in self.path().parent.glob("settings*")),
            ["settings.json"])

    def test_it_never_touches_the_database(self):
        db_before = Path(db.DATABASE_PATH).read_bytes()
        settings.set_theme_mode("dark")
        self.assertEqual(Path(db.DATABASE_PATH).read_bytes(), db_before)