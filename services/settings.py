"""Preferencias de la aplicación (por ahora, el tema claro/oscuro).

Se guardan en data/settings.json, junto a la base de datos.
"""

import json
import os
from pathlib import Path

from database import db

VALID_THEMES = ("light", "dark")
DEFAULTS = {"theme": "light"}


def _path():
    return Path(db.DATABASE_PATH).parent / "settings.json"


def load_settings():
    """Preferencias guardadas. Un archivo ausente o dañado no es un error:
    se usan los valores por defecto."""

    settings = dict(DEFAULTS)

    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return settings

    if isinstance(data, dict):
        settings.update(data)

    return settings


def save_settings(settings):
    """Guarda las preferencias de forma atómica (no deja un archivo a medias)."""

    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temporary, path)


def get_theme_mode():
    """'light' o 'dark' (claro si no hay nada guardado o el valor no es válido)."""

    value = load_settings().get("theme")

    return value if value in VALID_THEMES else DEFAULTS["theme"]


def set_theme_mode(mode):
    if mode not in VALID_THEMES:
        raise ValueError(f"Modo de tema no válido: {mode!r}.")

    settings = load_settings()
    settings["theme"] = mode
    save_settings(settings)