<<<<<<< HEAD
from database.db import get_filtered_transactions
from services.categories import get_all_categories
from services.validators import parse_date
=======

from datetime import datetime

from database.db import (
    get_filtered_transactions,
    get_transaction_categories
)
>>>>>>> origin/main


def filter_transactions(
    transaction_type=None,
    category=None,
    start_date=None,
    end_date=None,
    search_text=None
):
    """Valida los filtros y devuelve los movimientos correspondientes."""

    if transaction_type == "Todos":
        transaction_type = None

    elif transaction_type == "Ingreso":
        transaction_type = "income"

    elif transaction_type == "Gasto":
        transaction_type = "expense"

<<<<<<< HEAD
    elif transaction_type not in (None, "", "income", "expense"):
        raise ValueError("El tipo de movimiento no es válido.")

    if category in ("Todas", ""):
        category = None

    start_date = parse_date(start_date) if start_date else None
    end_date = parse_date(end_date) if end_date else None
=======
    elif transaction_type not in (None, "income", "expense"):
        raise ValueError("El tipo de movimiento no es válido.")

    if category == "Todas":
        category = None

    if start_date:
        datetime.strptime(start_date, "%Y-%m-%d")

    if end_date:
        datetime.strptime(end_date, "%Y-%m-%d")
>>>>>>> origin/main

    if start_date and end_date and start_date > end_date:
        raise ValueError(
            "La fecha inicial no puede ser posterior a la fecha final."
        )

    return get_filtered_transactions(
<<<<<<< HEAD
        transaction_type=transaction_type or None,
        category=category,
        start_date=start_date,
        end_date=end_date,
=======
        transaction_type=transaction_type,
        category=category,
        start_date=start_date or None,
        end_date=end_date or None,
>>>>>>> origin/main
        search_text=search_text.strip() if search_text else None
    )


def get_filter_categories():
<<<<<<< HEAD
    """Devuelve las categorías disponibles para el filtro
    (de ingresos y de gastos)."""

    return get_all_categories()
=======
    """Devuelve las categorías disponibles para el filtro."""

    return get_transaction_categories()
>>>>>>> origin/main
