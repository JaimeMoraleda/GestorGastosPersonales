"""Fechas: meses y calendario de repeticiones (semanal, mensual, anual)."""

from calendar import monthrange
from datetime import date, timedelta

FREQUENCIES = ("weekly", "monthly", "yearly")

# Tope de seguridad de fechas calculadas en una sola llamada
MAX_OCCURRENCES = 5000


def days_in_month(year, month):
    return monthrange(year, month)[1]


def add_months(value, months, day=None):
    """Suma `months` meses a una fecha. Si el día no existe en el mes de
    destino (31 de febrero), usa el último día del mes. `day` fija el día
    deseado (por defecto, el de la fecha original)."""

    index = value.year * 12 + (value.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    wanted = day if day is not None else value.day

    return date(year, month, min(wanted, days_in_month(year, month)))


def occurrence(start, frequency, n):
    """La repetición número `n` (0 = la fecha de inicio).

    Mensual y anual conservan el día de `start`: una regla del 31 cae el
    28 de febrero y vuelve al 31 en marzo (no se desplaza para siempre).
    """

    if frequency == "weekly":
        return start + timedelta(days=7 * n)

    if frequency == "monthly":
        return add_months(start, n, start.day)

    if frequency == "yearly":
        return add_months(start, 12 * n, start.day)

    raise ValueError(f"Frecuencia no válida: {frequency!r}")


def _first_index(start, frequency, after):
    """Un índice seguro desde el que empezar a buscar fechas posteriores a
    `after` (siempre por debajo del real, para no saltarse ninguna)."""

    if after is None or after <= start:
        return 0

    if frequency == "weekly":
        return max(0, (after - start).days // 7 - 1)

    if frequency == "monthly":
        months = (after.year - start.year) * 12 + after.month - start.month
        return max(0, months - 1)

    if frequency == "yearly":
        return max(0, after.year - start.year - 1)

    raise ValueError(f"Frecuencia no válida: {frequency!r}")


def occurrences(start, frequency, until, end=None, after=None):
    """Fechas programadas en el intervalo (after, min(until, end)].

    `until` y `end` están incluidos; `after` está excluido. Con `after` se
    empieza a calcular cerca de esa fecha, así que una regla muy antigua
    no obliga a recorrer toda su historia.
    """

    bound = min(until, end) if end else until
    n = _first_index(start, frequency, after)
    result = []

    for _ in range(MAX_OCCURRENCES):
        try:
            current = occurrence(start, frequency, n)
        except (OverflowError, ValueError):
            break  # más allá del año 9999

        if current > bound:
            break

        if after is None or current > after:
            result.append(current)

        n += 1

    return result