"""Colores de las series de los gráficos (categorías), claro y oscuro."""

from theme import theme_manager

SERIES_LIGHT = [
    "#315DA8", "#157A53", "#C93C3C", "#E09B32",
    "#7B5EA7", "#2A9DB5", "#D1679A", "#7A8794",
]

SERIES_DARK = [
    "#5B8DEF", "#2FB380", "#F06A6A", "#E8A94A",
    "#A78BDA", "#4FC3D9", "#EE8DBB", "#9AA6BD",
]


def get_series(count):
    """`count` colores distintos para el modo activo (se repiten si hacen falta)."""

    palette = SERIES_DARK if theme_manager.get_mode() == "dark" else SERIES_LIGHT

    return [palette[i % len(palette)] for i in range(count)]