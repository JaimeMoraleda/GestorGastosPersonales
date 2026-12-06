"""Categorías disponibles para movimientos, presupuestos y filtros.

La fuente de verdad es la tabla ``categories`` (ver category_manager.py).
Además se incluyen las categorías que aparezcan en movimientos o
presupuestos aunque no estén en la tabla, para que una categoría usada
nunca desaparezca de las listas.
"""

from constants import EXPENSE, INCOME
from database import category_db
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


def _names(transaction_type, include_inactive):
    """Nombres de un tipo: primero los de la tabla (en orden de creación) y
    después los usados en datos que no estén en la tabla."""

    rows = category_db.get_all(transaction_type, include_inactive=True)

    in_table = {row[1].casefold() for row in rows}

    names = [row[1] for row in rows if include_inactive or row[5]]

    used = list(get_transaction_categories(transaction_type))

    if transaction_type == EXPENSE:
        used += get_budget_categories()

    orphans = [name for name in used if name.casefold() not in in_table]

    return _merge(names, orphans)


def get_categories(transaction_type):
    """Categorías activas de un tipo, para los selectores."""

    return _names(parse_transaction_type(transaction_type), include_inactive=False)


def get_all_categories():
    """Todas las categorías (ingresos y gastos, también las archivadas, porque
    sus movimientos siguen existiendo) para los filtros."""

    return sorted(
        _merge(_names(EXPENSE, True), _names(INCOME, True)),
        key=str.casefold
    )


def resolve_category(transaction_type, category):
    """Limpia una categoría y reutiliza la grafía ya existente.

    Así "alimentación", "ALIMENTACIÓN " y "Alimentación" no se convierten
    en tres categorías distintas. También reconoce las archivadas.
    """

    transaction_type = parse_transaction_type(transaction_type)
    category = clean_category(category)

    for existing in _names(transaction_type, include_inactive=True):
        if existing.casefold() == category.casefold():
            return existing

    return category