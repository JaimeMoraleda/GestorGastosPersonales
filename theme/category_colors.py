"""Color de cada categoría, ajustado al modo claro u oscuro."""

from theme import palettes, theme_manager
from theme.chart_palette import SERIES_LIGHT
from theme.color_utils import ensure_contrast, is_valid_hex, normalize_hex, stable_index

# Contraste mínimo de un marcador de color sobre la superficie (WCAG 1.4.11)
MIN_CONTRAST = 3.0


def base_color(name, stored=None):
    """Color de la categoría: el guardado si es válido; si no, uno de la
    paleta elegido de forma estable a partir del nombre."""

    if is_valid_hex(stored):
        return normalize_hex(stored)

    return SERIES_LIGHT[stable_index(name, len(SERIES_LIGHT))]


def category_color(name, stored=None, mode=None):
    """Color (hex) de una categoría legible sobre la superficie del modo."""

    mode = mode or theme_manager.get_mode()
    surface = (palettes.DARK if mode == "dark" else palettes.LIGHT)["SURFACE"]

    return ensure_contrast(base_color(name, stored), surface, MIN_CONTRAST)


def category_color_pair(name, stored=None):
    """(claro, oscuro): para widgets de CustomTkinter, que cambian solos."""

    return (
        category_color(name, stored, "light"),
        category_color(name, stored, "dark"),
    )