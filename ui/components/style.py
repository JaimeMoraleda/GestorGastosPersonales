"""Puente entre el tema y CustomTkinter."""

import customtkinter as ctk

from theme import theme_manager


def font(spec):
    """Convierte una tupla de theme.typography en una fuente de CustomTkinter.

    Debe llamarse al construir un widget (no al importar el módulo), porque
    CTkFont necesita que ya exista la ventana principal.
    """

    family, size, *rest = spec
    weight = rest[0] if rest else "normal"

    return ctk.CTkFont(family=family, size=size, weight=weight)


def pair(name):
    """Color (claro, oscuro) del tema para un widget de CustomTkinter."""
    return theme_manager.color_pair(name)


def apply_mode(mode):
    """Cambia el modo del tema y de CustomTkinter a la vez."""

    theme_manager.set_mode(mode)
    ctk.set_appearance_mode(mode)