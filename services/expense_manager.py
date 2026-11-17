
from datetime import date, datetime

from database.db import (
    add_transaction,
    update_transaction
)


def register_transaction(
    transaction_type,
    category,
    description,
    amount,
    transaction_date=None
):
    """Registra un nuevo ingreso o gasto."""

    if transaction_type not in ("income", "expense"):
        raise ValueError("El tipo de movimiento no es válido.")

    if amount <= 0:
        raise ValueError("El importe debe ser mayor que cero.")

    if not category.strip():
        raise ValueError("La categoría no puede estar vacía.")

    if transaction_date is None:
        transaction_date = date.today().isoformat()

    datetime.strptime(transaction_date, "%Y-%m-%d")

    add_transaction(
        transaction_date,
        transaction_type,
        category,
        description,
        amount
    )


def edit_transaction(
    transaction_id,
    transaction_type,
    category,
    description,
    amount,
    transaction_date
):
    """Modifica un movimiento que ya existe."""

    if transaction_id <= 0:
        raise ValueError("El ID del movimiento no es válido.")

    if transaction_type not in ("income", "expense"):
        raise ValueError("El tipo de movimiento no es válido.")

    if amount <= 0:
        raise ValueError("El importe debe ser mayor que cero.")

    if not category.strip():
        raise ValueError("La categoría no puede estar vacía.")

    datetime.strptime(transaction_date, "%Y-%m-%d")

    updated_rows = update_transaction(
        transaction_id,
        transaction_date,
        transaction_type,
        category,
        description,
        amount
    )

    if updated_rows == 0:
        raise ValueError("No se ha encontrado el movimiento que quieres editar.")
    