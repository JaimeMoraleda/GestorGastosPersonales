"""Paletas de color claro y oscuro.

La paleta clara se toma de theme/colors.py (fuente única). La oscura define
los mismos nombres con valores pensados para fondos oscuros.
"""

from theme import colors

LIGHT = {name: getattr(colors, name) for name in dir(colors) if name.isupper()}

DARK = {
    # Superficies
    "BACKGROUND": "#12161F",
    "SURFACE": "#1C2230",
    "BORDER": "#2A3347",
    "PROGRESS_TRACK": "#2A3347",
    "SELECTION": "#2F4A7A",
    # Texto
    "TEXT_TITLE": "#E6EAF2",
    "TEXT": "#D5DAE5",
    "TEXT_MUTED": "#9AA6BD",
    "TEXT_ON_ACCENT": "white",
    "TEXT_ON_DARK_MUTED": "#C5D3E8",
    # Acentos (más claros para tener contraste sobre fondo oscuro)
    "PRIMARY": "#5B8DEF",
    "SUCCESS": "#2FB380",
    "DANGER": "#F06A6A",
    "WARNING": "#E8A94A",
    "BUTTON_NEUTRAL": "#2A3347",
    # Gráficos
    "GRID_LINE": "#3A4458",
    "CHART_REFERENCE": "#6B7A93",
    # Barra lateral
    "SIDEBAR": "#0B0E14",
    "SIDEBAR_HOVER": "#1C2230",
    "SIDEBAR_TEXT": "white",
}

# Significado financiero: igual que en la paleta clara
DARK["INCOME"] = DARK["SUCCESS"]
DARK["EXPENSE"] = DARK["DANGER"]
DARK["SAVINGS"] = DARK["PRIMARY"]