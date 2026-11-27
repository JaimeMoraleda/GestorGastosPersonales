"""Gestión de categorías: sugerencias y normalización."""

from constants import (
    DEFAULT_EXPENSE_CATEGORIES,
    DEFAULT_INCOME_CATEGORIES,
    EXPENSE,
    INCOME,
)
from database.db import get_budget_categories, get_transaction_categories
from services.validators import clean_category, parse_transaction_type


def _merge(*groups):
    """Une listas de categorías sin repetir (ignora mayúsculas/minúsculas)."""

    seen = set()
    result = []

    for group in groups:
        for category in group:
            key = category.casefold()

            if key not in seen:
                seen.add(key)
                result.append(category)

    return result


def get_categories(transaction_type):
    """Categorías disponibles para un tipo: las predeterminadas más las
    que ya se han usado en movimientos (y, en gastos, en presupuestos)."""

    transaction_type = parse_transaction_type(transaction_type)

    if transaction_type == INCOME:
        defaults = DEFAULT_INCOME_CATEGORIES
        extra = []
    else:
        defaults = DEFAULT_EXPENSE_CATEGORIES
        extra = get_budget_categories()

    used = get_transaction_categories(transaction_type)

    return _merge(defaults, used, extra)


def get_all_categories():
    """Todas las categorías conocidas (ingresos y gastos) para los filtros."""

    return sorted(
        _merge(get_categories(EXPENSE), get_categories(INCOME)),
        key=str.casefold
    )


def resolve_category(transaction_type, category):
    """Limpia una categoría y reutiliza la grafía ya existente.

    Así "alimentación", "ALIMENTACIÓN " y "Alimentación" no se convierten
    en tres categorías distintas.
    """

    category = clean_category(category)

    for existing in get_categories(transaction_type):
        if existing.casefold() == category.casefold():
            return existing

    return category
