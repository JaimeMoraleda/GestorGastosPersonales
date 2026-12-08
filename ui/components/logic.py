"""Lógica de presentación sin Tkinter (se puede probar sin abrir ventanas)."""

from math import isnan, sqrt

STATUS_COLORS = {
    "ok": "SUCCESS",
    "warning": "WARNING",
    "exceeded": "DANGER",
}

# Color del TEXTO de cada estado (el ámbar de la barra es demasiado claro
# para leerse como texto)
STATUS_TEXT_COLORS = {
    "ok": "SUCCESS",
    "warning": "WARNING_TEXT",
    "exceeded": "DANGER",
}

STATUS_TEXT = {
    "ok": "En orden",
    "warning": "Cerca del límite",
    "exceeded": "Excedido",
}


def progress_fraction(percent):
    """Porcentaje (puede superar 100) -> fracción 0..1 para una barra."""

    if percent is None or isnan(percent):
        return 0.0

    return max(0.0, min(percent / 100, 1.0))


def status_color_name(status):
    """Nombre del color del tema para un estado de presupuesto."""
    return STATUS_COLORS.get(status, "PRIMARY")

def status_text_color_name(status):
    """Nombre del color del tema para escribir el estado de un presupuesto."""
    return STATUS_TEXT_COLORS.get(status, "TEXT_MUTED")

def status_text(status):
    return STATUS_TEXT.get(status, "")


def format_amount(value):
    """Importe como '12.34 €' (sin '-0.00 €')."""

    if abs(value) < 0.005:
        value = 0.0

    return f"{value:.2f} €"



def budget_detail(item):
    """Texto bajo la barra de un presupuesto (item = estado de budget_manager)."""

    spent = format_amount(item["spent"])
    limit = format_amount(item["budget"])
    percent = f"{item['percent']:.0f}%"

    if item["status"] == "exceeded":
        return (
            f"{spent} de {limit}  ·  "
            f"te has pasado {format_amount(item['excess'])}  ({percent})"
        )

    return (
        f"{spent} de {limit}  ·  "
        f"quedan {format_amount(item['remaining'])}  ({percent})"
    )



def circle_spans(size):
    """Filas (y, x_inicio, x_fin) que dibujan un círculo relleno en un
    cuadrado de `size` píxeles (x_fin no incluido)."""

    radius = size / 2
    spans = []

    for y in range(size):
        offset = y + 0.5 - radius
        half = sqrt(max(0.0, radius * radius - offset * offset))
        start = max(0, round(radius - half))
        end = min(size, round(radius + half))

        if end > start:
            spans.append((y, start, end))

    return spans