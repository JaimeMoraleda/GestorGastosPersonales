"""Gestión del tema (claro u oscuro).

Este módulo no depende de Tkinter: solo sabe qué modo está activo y qué
color corresponde a cada nombre. La interfaz aplica el modo a sus widgets.
"""

from theme.palettes import DARK, LIGHT

MODES = ("light", "dark")

_current_mode = "light"


def get_mode():
    """Modo activo: 'light' o 'dark'."""
    return _current_mode


def set_mode(mode):
    """Cambia el modo activo y lo devuelve."""

    global _current_mode

    if mode not in MODES:
        raise ValueError(f"Modo de tema no válido: {mode!r}. Usa 'light' o 'dark'.")

    _current_mode = mode

    return _current_mode


def toggle_mode():
    """Alterna entre claro y oscuro y devuelve el nuevo modo."""
    return set_mode("dark" if _current_mode == "light" else "light")


def color_names():
    """Nombres de color disponibles."""
    return sorted(LIGHT)


def _lookup(palette, name):
    try:
        return palette[name]
    except KeyError:
        raise KeyError(f"Color de tema desconocido: {name!r}") from None


def get_color(name):
    """Color (hex) para el modo activo."""
    return _lookup(DARK if _current_mode == "dark" else LIGHT, name)


def color_pair(name):
    """(claro, oscuro): formato que usan los widgets de CustomTkinter, que
    cambian de color solos al cambiar el modo."""
    return (_lookup(LIGHT, name), _lookup(DARK, name))