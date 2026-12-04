import sqlite3

from constants import BUDGET_WARNING_PERCENT, EXPENSE
from database.db import (
    add_budget,
    delete_budget,
    get_budget,
    get_budgets,
    get_expenses_by_category_and_month,
    update_budget,
)
from services.categories import get_categories, resolve_category
from services.validators import (
    month_label,
    parse_amount,
    parse_date,
    parse_id,
    parse_month,
)

# Estados posibles de un presupuesto
STATUS_OK = "ok"
STATUS_WARNING = "warning"
STATUS_EXCEEDED = "exceeded"


# --------------------------------------------------
# VALIDACIÓN
# --------------------------------------------------

def validate_budget(category, month, amount):
    """Comprueba que los datos de un presupuesto sean válidos.

    Devuelve (categoría, mes, importe) normalizados. La categoría debe ser
    de gastos: una de las predeterminadas o una ya usada en algún gasto.
    """

    if not isinstance(category, str) or not category.strip():
        raise ValueError("La categoría no puede estar vacía.")

    category = resolve_category(EXPENSE, category)

    if category.casefold() not in {
        c.casefold() for c in get_categories(EXPENSE)
    }:
        raise ValueError(
            "Solo puedes crear presupuestos para categorías de gastos. "
            "Para usar una categoría nueva, registra antes un gasto en ella."
        )

    month = parse_month(month)
    amount = parse_amount(amount, "El presupuesto")

    return category, month, amount


def _find_duplicate(category, month, ignore_id=None):
    """Busca otro presupuesto con la misma categoría y mes."""

    for budget in get_budgets(month):
        if budget[1].casefold() == category.casefold() and budget[0] != ignore_id:
            return budget

    return None


# --------------------------------------------------
# CRUD
# --------------------------------------------------

def create_budget(category, month, amount):
    """Crea un presupuesto mensual."""

    category, month, amount = validate_budget(category, month, amount)

    if _find_duplicate(category, month):
        raise ValueError(
            f"Ya existe un presupuesto de {category} para {month_label(month)}. "
            "Selecciónalo en la tabla para modificarlo."
        )

    add_budget(category, month, amount)


def find_budget(budget_id):
    """Devuelve un presupuesto por su ID, o None si no existe."""

    budget_id = parse_id(budget_id, "El identificador del presupuesto")

    return get_budget(budget_id)


def get_monthly_budgets(month):
    """Devuelve los presupuestos de un mes concreto."""

    return get_budgets(parse_month(month))


def edit_budget(budget_id, category, month, amount):
    """Modifica un presupuesto existente."""

    budget_id = parse_id(budget_id, "El identificador del presupuesto")

    category, month, amount = validate_budget(category, month, amount)

    if get_budget(budget_id) is None:
        raise ValueError("No se ha encontrado el presupuesto que quieres editar.")

    if _find_duplicate(category, month, ignore_id=budget_id):
        raise ValueError(
            f"Ya existe otro presupuesto de {category} para {month_label(month)}."
        )

    try:
        return update_budget(budget_id, category, month, amount)
    except sqlite3.IntegrityError:
        raise ValueError(
            f"Ya existe otro presupuesto de {category} para {month_label(month)}."
        )


def remove_budget(budget_id):
    """Elimina un presupuesto existente."""

    budget_id = parse_id(budget_id, "El identificador del presupuesto")

    deleted = delete_budget(budget_id)

    if deleted == 0:
        raise ValueError("No se ha encontrado el presupuesto que quieres eliminar.")

    return deleted


def copy_budgets(from_month, to_month):
    """Copia los presupuestos de un mes a otro sin pisar los existentes.

    Devuelve cuántos presupuestos se han creado.
    """

    from_month = parse_month(from_month)
    to_month = parse_month(to_month)

    if from_month == to_month:
        raise ValueError("El mes de origen y el de destino son el mismo.")

    created = 0

    for _, category, _, amount in get_budgets(from_month):
        if not _find_duplicate(category, to_month):
            add_budget(category, to_month, amount)
            created += 1

    return created


# --------------------------------------------------
# SEGUIMIENTO: GASTADO, RESTANTE Y EXCESO
# --------------------------------------------------

def _spent_by_category(month):
    """Gasto del mes por categoría, agrupando sin distinguir mayúsculas."""

    spent = {}

    for category, total in get_expenses_by_category_and_month(month):
        key = category.casefold()
        name, previous = spent.get(key, (category, 0.0))
        spent[key] = (name, previous + float(total))

    return spent


def _build_status(budget_id, category, month, limit, spent):
    spent = round(spent, 2)
    limit = round(limit, 2)
    remaining = round(limit - spent, 2)
    percent = (spent / limit * 100) if limit > 0 else 0.0

    if spent > limit:
        status = STATUS_EXCEEDED
    elif percent >= BUDGET_WARNING_PERCENT:
        status = STATUS_WARNING
    else:
        status = STATUS_OK

    return {
        "id": budget_id,
        "category": category,
        "month": month,
        "budget": limit,
        "spent": spent,
        "remaining": max(remaining, 0.0),
        "excess": round(max(-remaining, 0.0), 2),
        "percent": round(percent, 1),
        "status": status,
    }


def get_budget_status(month):
    """Estado de cada presupuesto del mes: gastado, restante y exceso."""

    month = parse_month(month)
    spent = _spent_by_category(month)

    result = []

    for budget_id, category, _, limit in get_budgets(month):
        total = spent.get(category.casefold(), (category, 0.0))[1]
        result.append(_build_status(budget_id, category, month, limit, total))

    return result


def get_budget_summary(month):
    """Resumen global del mes: totales y gasto fuera de presupuesto."""

    month = parse_month(month)
    statuses = get_budget_status(month)
    spent = _spent_by_category(month)

    budgeted = {item["category"].casefold() for item in statuses}

    unbudgeted = sorted(
        (
            (name, round(total, 2))
            for key, (name, total) in spent.items()
            if key not in budgeted
        ),
        key=lambda item: -item[1]
    )

    total_budget = round(sum(item["budget"] for item in statuses), 2)
    total_spent = round(sum(item["spent"] for item in statuses), 2)
    total = _build_status(None, "Total", month, total_budget, total_spent) \
        if statuses else None

    return {
        "month": month,
        "items": statuses,
        "total": total,
        "exceeded": [i for i in statuses if i["status"] == STATUS_EXCEEDED],
        "unbudgeted": unbudgeted,
        "unbudgeted_total": round(sum(t for _, t in unbudgeted), 2),
    }


def check_budget_alert(category, transaction_date):
    """Devuelve el estado del presupuesto afectado por un gasto.

    Devuelve None si esa categoría no tiene presupuesto ese mes. Se usa
    justo después de registrar un gasto para avisar al usuario.
    """

    month = parse_date(transaction_date)[:7]
    key = category.strip().casefold()

    for item in get_budget_status(month):
        if item["category"].casefold() == key:
            return item

    return None


def describe_status(item):
    """Texto corto con el estado de un presupuesto."""

    if item["status"] == STATUS_EXCEEDED:
        return (
            f"Te has pasado {item['excess']:.2f} € en {item['category']} "
            f"({item['spent']:.2f} € de {item['budget']:.2f} €)."
        )

    return (
        f"Te quedan {item['remaining']:.2f} € en {item['category']} "
        f"({item['percent']:.0f}% usado)."
    )
