from datetime import date

from database.db import (
    add_transaction,
    delete_transaction,
    get_transaction,
    update_transaction,
)
from services.categories import resolve_category
from services.category_manager import ensure_category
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


def _register_category(category, transaction_type):
    """Crea la categoría si es nueva (o la restaura si estaba archivada).

    Se hace después de guardar el movimiento: si algo fallara aquí, el
    movimiento ya está a salvo y las categorías que se usan en movimientos
    aparecen siempre en las listas.
    """

    try:
        ensure_category(category, transaction_type)
    except Exception:
        pass


def register_transaction(
    transaction_type,
    category,
    description,
    amount,
    transaction_date=None
):
    """Registra un nuevo ingreso o gasto y devuelve su ID."""

    if transaction_date is None:
        transaction_date = date.today().isoformat()

    (
        transaction_type,
        category,
        description,
        amount,
        transaction_date
    ) = _validate_transaction(
        transaction_type, category, description, amount, transaction_date
    )

    transaction_id = add_transaction(
        transaction_date,
        transaction_type,
        category,
        description,
        amount
    )

    _register_category(category, transaction_type)

    return transaction_id


def edit_transaction(
    transaction_id,
    transaction_type,
    category,
    description,
    amount,
    transaction_date
):
    """Modifica un movimiento que ya existe."""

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

    
    _register_category(category, transaction_type)



def find_transaction(transaction_id):
    """Devuelve un movimiento por su ID, o None si no existe."""

    transaction_id = parse_id(transaction_id, "El ID del movimiento")

    return get_transaction(transaction_id)


def remove_transaction(transaction_id):
    """Elimina un movimiento. Avisa si no existe."""

    transaction_id = parse_id(transaction_id, "El ID del movimiento")

    if delete_transaction(transaction_id) == 0:
        raise ValueError("No se ha encontrado el movimiento que quieres eliminar.")