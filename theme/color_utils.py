"""Utilidades de color: contraste (WCAG) y ajuste de colores elegidos por el usuario."""

import colorsys
import re
import zlib

_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def is_valid_hex(value):
    """¿Es un color '#RRGGBB'? (None, '' o cualquier otro texto: no)."""
    return isinstance(value, str) and bool(_HEX.match(value.strip()))


def normalize_hex(value):
    """'#4c78c9' -> '#4C78C9'. Acepta también 'white' y 'black'."""

    if value == "white":
        return "#FFFFFF"

    if value == "black":
        return "#000000"

    if not is_valid_hex(value):
        raise ValueError(f"Color no válido: {value!r}")

    return value.strip().upper()


def _rgb(value):
    value = normalize_hex(value)
    return [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def relative_luminance(value):
    def channel(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in _rgb(value))

    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    """Relación de contraste WCAG entre dos colores (de 1 a 21)."""

    la, lb = relative_luminance(a), relative_luminance(b)

    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def ensure_contrast(color, background, minimum=3.0):
    """Devuelve `color` si ya contrasta lo suficiente con `background`; si no,
    lo oscurece (fondo claro) o lo aclara (fondo oscuro) conservando el tono.

    3.0 es el mínimo de WCAG para elementos gráficos (marcadores, barras).
    """

    color = normalize_hex(color)

    if contrast_ratio(color, background) >= minimum:
        return color

    r, g, b = _rgb(color)
    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)

    step = -0.02 if relative_luminance(background) > 0.5 else 0.02

    for _ in range(60):
        lightness = min(1.0, max(0.0, lightness + step))
        red, green, blue = colorsys.hls_to_rgb(hue, lightness, saturation)
        candidate = "#{:02X}{:02X}{:02X}".format(
            round(red * 255), round(green * 255), round(blue * 255)
        )

        if contrast_ratio(candidate, background) >= minimum:
            return candidate

    return candidate


def stable_index(name, size):
    """Posición estable (0..size-1) para un nombre: el mismo nombre da siempre
    la misma, sin importar mayúsculas ni espacios, entre ejecuciones."""

    key = (name or "").strip().casefold().encode("utf-8")

    return zlib.crc32(key) % size