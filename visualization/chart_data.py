"""Preparación de datos para los gráficos (sin matplotlib)."""

from utils.money_utils import from_cents, to_cents

_MONTH_NAMES = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
]


def group_categories(items, max_items=7, other_label="Otros"):
    """Deja las `max_items` categorías con más gasto y suma el resto en
    «Otros». `items` es una lista de (categoría, importe).

    La suma se hace en céntimos, así que es exacta.
    """

    ordered = sorted(items, key=lambda item: -item[1])

    if len(ordered) <= max_items:
        return [(name, from_cents(to_cents(amount))) for name, amount in ordered]

    kept = ordered[:max_items]
    rest = sum(to_cents(amount) for _, amount in ordered[max_items:])

    return [(name, from_cents(to_cents(amount))) for name, amount in kept] + [
        (other_label, from_cents(rest))
    ]


def with_percentages(items):
    """[(nombre, importe)] -> [(nombre, importe, % del total)]."""

    total = sum(amount for _, amount in items)

    if total <= 0:
        return [(name, amount, 0.0) for name, amount in items]

    return [(name, amount, amount / total * 100) for name, amount in items]


def short_month(month):
    """'2026-11' -> 'nov 26'."""

    year, number = month.split("-")

    return f"{_MONTH_NAMES[int(number) - 1]} {year[2:]}"


def has_activity(series):
    """¿Algún mes de la serie tiene ingresos o gastos?"""
    return any(month["income"] or month["expenses"] for month in series)


def line_values(series, key):
    """Valores de una línea; los meses sin ningún movimiento quedan como
    hueco (NaN) para no dibujar una caída falsa a cero."""

    return [
        month[key] if (month["income"] or month["expenses"]) else float("nan")
        for month in series
    ]