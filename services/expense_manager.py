<<<<<<< HEAD
from datetime import date

from database.db import add_transaction, update_transaction
from services.categories import resolve_category
from services.validators import (
    clean_description,
    parse_amount,
    parse_date,
    parse_id,
    parse_transaction_type,
)


def _validate_transaction(
    transaction_type, category, description, amount, transaction_date
):
    """Valida y normaliza todos los campos de un movimiento."""

    transaction_type = parse_transaction_type(transaction_type)
    amount = parse_amount(amount)
    category = resolve_category(transaction_type, category)
    description = clean_description(description)
    transaction_date = parse_date(transaction_date)

    return transaction_type, category, description, amount, transaction_date


=======

from datetime import date, datetime

from database.db import (
    add_transaction,
    update_transaction
)


>>>>>>> origin/main
def register_transaction(
    transaction_type,
    category,
    description,
    amount,
    transaction_date=None
):
<<<<<<< HEAD
    """Registra un nuevo ingreso o gasto y devuelve su ID."""
=======
    """Registra un nuevo ingreso o gasto."""

    if transaction_type not in ("income", "expense"):
        raise ValueError("El tipo de movimiento no es válido.")

    if amount <= 0:
        raise ValueError("El importe debe ser mayor que cero.")

    if not category.strip():
        raise ValueError("La categoría no puede estar vacía.")
>>>>>>> origin/main

    if transaction_date is None:
        transaction_date = date.today().isoformat()

<<<<<<< HEAD
    (
        transaction_type,
        category,
        description,
        amount,
        transaction_date
    ) = _validate_transaction(
        transaction_type, category, description, amount, transaction_date
    )

    return add_transaction(
=======
    datetime.strptime(transaction_date, "%Y-%m-%d")

    add_transaction(
>>>>>>> origin/main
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

<<<<<<< HEAD
    transaction_id = parse_id(transaction_id, "El ID del movimiento")

    (
        transaction_type,
        category,
        description,
        amount,
        transaction_date
    ) = _validate_transaction(
        transaction_type, category, description, amount, transaction_date
    )
=======
    if transaction_id <= 0:
        raise ValueError("El ID del movimiento no es válido.")

    if transaction_type not in ("income", "expense"):
        raise ValueError("El tipo de movimiento no es válido.")

    if amount <= 0:
        raise ValueError("El importe debe ser mayor que cero.")

    if not category.strip():
        raise ValueError("La categoría no puede estar vacía.")

    datetime.strptime(transaction_date, "%Y-%m-%d")
>>>>>>> origin/main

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
<<<<<<< HEAD
=======
    
>>>>>>> origin/main
