"""Lógica de presentación de las vistas, sin Tkinter (se puede probar)."""

import unicodedata

from services.budget_manager import describe_status
from services.validators import parse_month

def read_month(text):
    """Texto de un selector de mes -> 'AAAA-MM' normalizado, o None."""

    try:
        return parse_month(text)
    except ValueError:
        return None


# --------------------------------------------------------- vista de presupuestos

def remaining_card(total):
    """Tercera tarjeta de presupuestos: (título, importe, color del tema).

    `total` es el resumen global de get_budget_summary (None si no hay
    presupuestos).
    """

    if total is None:
        return "RESTANTE", 0.0, "SUCCESS"

    if total["excess"] > 0:
        return "EXCESO", total["excess"], "DANGER"

    return "RESTANTE", total["remaining"], "SUCCESS"


def summary_alert(summary):
    """Mensaje bajo las tarjetas: (texto, color del tema)."""

    if not summary["items"]:
        return "", "TEXT"

    exceeded = summary["exceeded"]

    if exceeded:
        names = ", ".join(item["category"] for item in exceeded)
        return f"⚠ Presupuestos excedidos: {names}", "DANGER"

    return "✔ Ningún presupuesto excedido este mes.", "SUCCESS"


def remaining_text(item):
    """Columna 'Restante / exceso' de la tabla de presupuestos."""

    if item["status"] == "exceeded":
        return f"-{item['excess']:.2f} €"

    return f"{item['remaining']:.2f} €"


# ------------------------------------------------------- vista de estadísticas

def _money(value):
    return f"{value:.2f} €"


def _signed(value):
    return f"{value:+.2f} €"


def _percent(value):
    return "—" if value is None else f"{value:+.1f}%"


def _delta_tags(diff, higher_is_better):
    """Verde si el cambio es bueno, rojo si es malo, sin color si no hay."""

    if diff == 0:
        return ()

    good = (diff > 0) == higher_is_better

    return ("good",) if good else ("bad",)


def comparison_rows(comparison, max_categories=6):
    """Filas de la tabla de comparación: lista de (valores, etiquetas)."""

    rows = []
    totals = comparison["totals"]

    # En los gastos subir es malo; en ingresos y ahorro es bueno
    for name, key, higher_is_better in (
        ("Ingresos", "income", True),
        ("Gastos", "expenses", False),
        ("Ahorro", "savings", True),
    ):
        data = totals[key]
        rows.append((
            (name, _money(data["a"]), _money(data["b"]),
             _signed(data["diff"]), _percent(data["pct"])),
            _delta_tags(data["diff"], higher_is_better) + ("total",),
        ))

    rate_a = comparison["a"]["savings_rate"]
    rate_b = comparison["b"]["savings_rate"]

    rows.append((
        ("Tasa de ahorro",
         "—" if rate_a is None else f"{rate_a:.1f}%",
         "—" if rate_b is None else f"{rate_b:.1f}%",
         "", ""),
        (),
    ))

    for item in comparison["categories"][:max_categories]:
        rows.append((
            (f"   Gasto en {item['category']}",
             _money(item["a"]), _money(item["b"]),
             _signed(item["diff"]), _percent(item["pct"])),
            _delta_tags(item["diff"], False),
        ))

    return rows


# ------------------------------------------------------- vista de movimientos

TYPE_LABELS = {"income": "Ingreso", "expense": "Gasto"}

COLUMN_TITLES = {
    "id": "ID",
    "date": "Fecha",
    "type": "Tipo",
    "category": "Categoría",
    "description": "Descripción",
    "amount": "Importe",
}

# Posición de cada columna en las filas que devuelve la base de datos
_COLUMN_INDEX = {
    "id": 0, "date": 1, "type": 2, "category": 3, "description": 4, "amount": 5,
}


def type_label(transaction_type):
    return TYPE_LABELS.get(transaction_type, transaction_type)


def _text_key(text):
    """Clave de orden sin acentos ni mayúsculas ('Álvaro' junto a 'Ana')."""

    normalized = unicodedata.normalize("NFD", text or "")
    stripped = "".join(c for c in normalized if not unicodedata.combining(c))

    return stripped.casefold()


def sort_transactions(transactions, column, descending=False):
    """Ordena filas de movimientos por una columna (desempata por ID)."""

    if column not in _COLUMN_INDEX:
        raise ValueError(f"Columna desconocida: {column!r}")

    index = _COLUMN_INDEX[column]

    def key(transaction):
        value = transaction[index]

        if column in ("id", "amount"):
            return value, transaction[0]

        if column == "type":
            value = type_label(value)

        return _text_key(value), transaction[0]

    return sorted(transactions, key=key, reverse=descending)


def next_sort(current, column):
    """Estado de orden tras pulsar una cabecera: (columna, descendente).

    Una columna nueva ordena de menor a mayor; pulsar la misma la invierte.
    """

    if current is None or current[0] != column:
        return column, False

    return column, not current[1]


def heading_text(column, sort_state):
    """Título de una cabecera con la flecha de orden si corresponde."""

    title = COLUMN_TITLES[column]

    if sort_state is not None and sort_state[0] == column:
        return f"{title} {'▼' if sort_state[1] else '▲'}"

    return title


def transaction_row(transaction):
    """Fila de la tabla: (valores, etiqueta de color)."""

    transaction_id, date, kind, category, description, amount = transaction

    return (
        (transaction_id, date, type_label(kind), category,
         description or "", f"{amount:.2f} €"),
        kind,
    )


def filters_active(filters):
    """¿Hay algún filtro aplicado? (`filters` es el diccionario del panel)."""

    if not filters:
        return False

    if filters.get("transaction_type") not in (None, "", "Todos"):
        return True

    if filters.get("category") not in (None, "", "Todas"):
        return True

    return any(
        (filters.get(key) or "").strip()
        for key in ("start_date", "end_date", "search_text")
    )


def empty_transactions_message(has_filters):
    """Texto del estado vacío: (título, mensaje, texto del botón o None)."""

    if has_filters:
        return (
            "Ningún movimiento coincide con los filtros",
            "Prueba con otras fechas, otra categoría o un texto distinto.",
            "Limpiar filtros",
        )

    return (
        "Todavía no hay movimientos",
        "Registra tu primer ingreso o gasto con los botones de arriba.",
        None,
    )


def save_message(is_edit, alert):
    """Mensaje tras guardar un movimiento: (texto, 'info' o 'warning').

    `alert` es el estado del presupuesto afectado (o None).
    """

    base = (
        "Los cambios se han guardado correctamente."
        if is_edit
        else "El movimiento se ha registrado correctamente."
    )

    if not alert:
        return base, "info"

    level = "warning" if alert["status"] == "exceeded" else "info"

    return f"{base}\n\nPresupuesto: {describe_status(alert)}", level