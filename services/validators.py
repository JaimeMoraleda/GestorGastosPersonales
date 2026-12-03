"""Validaciones y normalización de datos compartidas por los servicios."""

import re
from datetime import date, datetime
from math import isfinite

from constants import (
    EXPENSE,
    INCOME,
    MAX_AMOUNT,
    MAX_CATEGORY_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    MAX_YEAR,
    MIN_YEAR,
)

from utils.money_utils import from_cents, to_cents

def parse_amount(value, label="El importe"):
    """Convierte un importe a float con 2 decimales.

    Acepta números y textos como "12,50", "12.50", "1.234,56" o "1,234.56".
    Rechaza vacíos, NaN, infinitos, negativos, cero y cantidades absurdas.
    """

    if isinstance(value, bool):
        raise ValueError(f"{label} no es un número válido.")

    if isinstance(value, str):
        text = value.strip().replace(" ", "").replace("€", "")

        if not text:
            raise ValueError(f"{label} no puede estar vacío.")

        # El último separador que aparece es el decimal
        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        else:
            text = text.replace(",", ".")

        value = text

    try:
        amount = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} no es un número válido.")

    if not isfinite(amount):
        raise ValueError(f"{label} no es un número válido.")

    amount = from_cents(to_cents(amount))

    if amount <= 0:
        raise ValueError(f"{label} debe ser mayor que cero.")

    if amount > MAX_AMOUNT:
        raise ValueError(
            f"{label} es demasiado grande (máximo {MAX_AMOUNT:,.0f} €)."
            .replace(",", ".")
        )

    return amount


def parse_date(value):
    """Valida una fecha y la devuelve siempre como AAAA-MM-DD."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError("La fecha no puede estar vacía.")

    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d")
    except ValueError:
        raise ValueError(
            "La fecha no es válida. Usa el formato AAAA-MM-DD (por ejemplo, 2026-03-15)."
        )

    if not MIN_YEAR <= parsed.year <= MAX_YEAR:
        raise ValueError(
            f"El año debe estar entre {MIN_YEAR} y {MAX_YEAR}."
        )

    return parsed.strftime("%Y-%m-%d")


def parse_month(value):
    """Valida un mes y lo devuelve siempre como AAAA-MM."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError("El mes no puede estar vacío.")

    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m")
    except ValueError:
        raise ValueError("El mes debe tener el formato AAAA-MM.")

    if not MIN_YEAR <= parsed.year <= MAX_YEAR:
        raise ValueError(
            f"El año debe estar entre {MIN_YEAR} y {MAX_YEAR}."
        )

    return parsed.strftime("%Y-%m")


def parse_transaction_type(value):
    """Acepta 'income'/'expense' (y 'Ingreso'/'Gasto' de la interfaz)."""

    mapping = {
        INCOME: INCOME,
        EXPENSE: EXPENSE,
        "Ingreso": INCOME,
        "Gasto": EXPENSE,
    }

    if value not in mapping:
        raise ValueError("El tipo de movimiento no es válido.")

    return mapping[value]


def clean_category(value):
    """Quita espacios sobrantes y comprueba la longitud de una categoría."""

    if not isinstance(value, str):
        raise ValueError("La categoría no es válida.")

    category = re.sub(r"\s+", " ", value).strip()

    if not category:
        raise ValueError("La categoría no puede estar vacía.")

    if len(category) > MAX_CATEGORY_LENGTH:
        raise ValueError(
            f"La categoría no puede superar {MAX_CATEGORY_LENGTH} caracteres."
        )

    return category


def clean_description(value):
    """Normaliza la descripción (opcional) de un movimiento."""

    if value is None:
        return ""

    if not isinstance(value, str):
        raise ValueError("La descripción no es válida.")

    description = value.strip()

    if len(description) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(
            f"La descripción no puede superar {MAX_DESCRIPTION_LENGTH} caracteres."
        )

    return description


def parse_id(value, label="El identificador"):
    """Valida un identificador numérico positivo."""

    if isinstance(value, bool):
        raise ValueError(f"{label} no es válido.")

    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} no es válido.")

    if number != value and not isinstance(value, str):
        raise ValueError(f"{label} no es válido.")

    if number <= 0:
        raise ValueError(f"{label} no es válido.")

    return number


def current_month():
    """Mes actual en formato AAAA-MM."""
    return date.today().strftime("%Y-%m")


def shift_month(month, delta):
    """Desplaza un mes AAAA-MM `delta` meses (puede ser negativo)."""

    year, number = (int(part) for part in parse_month(month).split("-"))
    index = year * 12 + (number - 1) + delta
    new_year, new_number = divmod(index, 12)

    return f"{new_year:04d}-{new_number + 1:02d}"


def month_label(month):
    """'2026-03' -> 'marzo 2026'."""

    names = [
        "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
        "agosto", "septiembre", "octubre", "noviembre", "diciembre"
    ]

    year, number = parse_month(month).split("-")

    return f"{names[int(number) - 1]} {year}"
