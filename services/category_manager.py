"""Gestión de categorías: crear, renombrar, personalizar, archivar,
eliminar y fusionar.

Es la capa que la interfaz usa. Valida todo y devuelve errores ValueError
con mensajes pensados para mostrarse tal cual.
"""

import re
import sqlite3
import unicodedata

from constants import EXPENSE, INCOME, MAX_CATEGORY_LENGTH
from database import category_db

MAX_NAME_LENGTH = MAX_CATEGORY_LENGTH
MAX_ICON_LENGTH = 8

# Colores intermedios: se ven bien sobre fondo claro y oscuro
COLOR_CHOICES = [
    "#4C78C9", "#2FA37A", "#E0674F", "#E0A030",
    "#8A6BC0", "#2AA3B8", "#D1679A", "#7A8794",
    "#6BAA3E", "#C9803A", "#3E8F9E", "#A85A7A",
]

ICON_CHOICES = [
    "🛒", "🏠", "🚗", "🍽️", "🎬", "💊", "🎓", "👕", "✈️", "🎁",
    "📱", "💡", "🐾", "💼", "💰", "📈", "🏦", "🧾", "☕", "🎮",
]

_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
_TYPES = (INCOME, EXPENSE)


# ----------------------------------------------------------------- validación

def _clean_name(name):

    if not isinstance(name, str):
        raise ValueError("El nombre de la categoría no es válido.")

    name = " ".join(name.split())

    if not name:
        raise ValueError("El nombre de la categoría no puede estar vacío.")

    if len(name) > MAX_NAME_LENGTH:
        raise ValueError(
            f"El nombre no puede superar los {MAX_NAME_LENGTH} caracteres."
        )

    return name


def _clean_type(category_type):

    if category_type not in _TYPES:
        raise ValueError("El tipo de categoría debe ser ingreso o gasto.")

    return category_type


def _clean_color(color):

    if not isinstance(color, str) or not _HEX_COLOR.match(color.strip()):
        raise ValueError("El color debe tener el formato #RRGGBB.")

    return color.strip().upper()


def _clean_icon(icon):

    if icon is None:
        return ""

    if not isinstance(icon, str):
        raise ValueError("El icono no es válido.")

    icon = icon.strip()

    if len(icon) > MAX_ICON_LENGTH:
        raise ValueError("El icono es demasiado largo: usa un único emoji.")

    return icon


def _same_name(a, b):
    return a.casefold() == b.casefold()


def _sort_key(name):
    """Orden sin acentos ni mayúsculas ('Álvaro' junto a 'Ana')."""

    normalized = unicodedata.normalize("NFD", name)
    stripped = "".join(c for c in normalized if not unicodedata.combining(c))

    return stripped.casefold()


def _to_dict(row):
    category_id, name, category_type, color, icon, active = row

    return {
        "id": category_id,
        "name": name,
        "type": category_type,
        "color": color,
        "icon": icon,
        "active": bool(active),
    }


def _require(category_id):
    """Fila de la categoría o ValueError si no existe."""

    try:
        row = category_db.get_by_id(int(category_id))
    except (TypeError, ValueError):
        row = None

    if row is None:
        raise ValueError("La categoría seleccionada ya no existe.")

    return row


def _find_duplicate(name, category_type, ignore_id=None):
    """Otra categoría del mismo tipo con el mismo nombre (sin distinguir
    mayúsculas), activa o archivada. None si no hay."""

    for row in category_db.get_all(category_type, include_inactive=True):
        if row[0] != ignore_id and _same_name(row[1], name):
            return row

    return None


def _duplicate_message(row):
    if row[5]:
        return f"Ya existe una categoría llamada «{row[1]}»."

    return (
        f"Ya existe una categoría archivada llamada «{row[1]}». "
        "Restáurala en lugar de crear otra."
    )


def _next_color(category_type):
    count = len(category_db.get_all(category_type, include_inactive=True))
    return COLOR_CHOICES[count % len(COLOR_CHOICES)]


# ------------------------------------------------------------------- consulta

def list_categories(transaction_type=None, include_inactive=False, with_usage=False):
    """Categorías ordenadas por nombre. Cada una es un diccionario con
    id, name, type, color, icon y active (y transactions / budgets si
    `with_usage`)."""

    if transaction_type is not None:
        _clean_type(transaction_type)

    rows = category_db.get_all(transaction_type, include_inactive)

    result = []

    for row in sorted(rows, key=lambda r: (r[2], _sort_key(r[1]))):
        item = _to_dict(row)

        if with_usage:
            item["transactions"], item["budgets"] = category_db.count_usage(
                item["type"], item["name"]
            )

        result.append(item)

    return result


def find_category(category_id):
    """Una categoría (diccionario) o None."""

    try:
        row = category_db.get_by_id(int(category_id))
    except (TypeError, ValueError):
        return None

    return _to_dict(row) if row else None


def get_color_map(transaction_type=EXPENSE):
    """{nombre: color} de todas las categorías del tipo (también las
    archivadas, porque sus movimientos antiguos siguen existiendo)."""

    _clean_type(transaction_type)

    return {
        row[1]: row[3]
        for row in category_db.get_all(transaction_type, include_inactive=True)
    }


# ------------------------------------------------------------------- cambios

def create_category(name, transaction_type, color=None, icon=""):
    """Crea una categoría y devuelve su ID. Sin color, elige uno de la paleta."""

    name = _clean_name(name)
    transaction_type = _clean_type(transaction_type)
    color = _clean_color(color) if color else _next_color(transaction_type)
    icon = _clean_icon(icon)

    duplicate = _find_duplicate(name, transaction_type)

    if duplicate:
        raise ValueError(_duplicate_message(duplicate))

    try:
        return category_db.insert(name, transaction_type, color, icon)

    except sqlite3.IntegrityError:
        raise ValueError(f"Ya existe una categoría llamada «{name}».") from None


def ensure_category(name, transaction_type):
    """ID de la categoría; la crea si no existe y la restaura si estaba
    archivada. Sirve para cuando se usa un nombre nuevo al registrar un
    movimiento o un presupuesto."""

    name = _clean_name(name)
    transaction_type = _clean_type(transaction_type)

    existing = _find_duplicate(name, transaction_type)

    if existing:
        if not existing[5]:
            category_db.set_active(existing[0], True)
        return existing[0]

    return create_category(name, transaction_type)


def edit_category(category_id, name, color, icon=""):
    """Cambia nombre, color e icono. Si cambia el nombre, los movimientos y
    presupuestos de esa categoría pasan a usar el nuevo."""

    row = _require(category_id)

    name = _clean_name(name)
    color = _clean_color(color)
    icon = _clean_icon(icon)

    duplicate = _find_duplicate(name, row[2], ignore_id=row[0])

    if duplicate:
        raise ValueError(_duplicate_message(duplicate))

    try:
        category_db.update(row[0], name, color, icon)

    except sqlite3.IntegrityError:
        raise ValueError(
            "No se ha podido cambiar el nombre: hay presupuestos que "
            "coinciden con otra variante del mismo nombre."
        ) from None


def archive_category(category_id):
    """Oculta la categoría de los selectores. No toca sus movimientos."""

    row = _require(category_id)
    category_db.set_active(row[0], False)


def restore_category(category_id):
    row = _require(category_id)
    category_db.set_active(row[0], True)


def delete_category(category_id):
    """Elimina una categoría que no se usa en ningún movimiento ni presupuesto."""

    row = _require(category_id)
    transactions, budgets = category_db.count_usage(row[2], row[1])
    recurring = category_db.count_recurring(row[2], row[1])

    if transactions or budgets or recurring:
        parts = []

        if transactions:
            parts.append(f"{transactions} movimiento(s)")

        if budgets:
            parts.append(f"{budgets} presupuesto(s)")

        if recurring:
            parts.append(f"{recurring} movimiento(s) recurrente(s)")

        raise ValueError(
            f"«{row[1]}» se usa en {' y '.join(parts)}. "
            "Fusiónala con otra categoría o archívala."
        )

    category_db.delete(row[0])


def merge_categories(source_id, target_id):
    """Fusiona `source` dentro de `target` y devuelve un resumen.

    Los movimientos pasan a la categoría destino. Los presupuestos también;
    si la destino ya tenía presupuesto ese mes, se suman.
    """

    source = _require(source_id)
    target = _require(target_id)

    if source[0] == target[0]:
        raise ValueError("Elige dos categorías distintas para fusionar.")

    if source[2] != target[2]:
        raise ValueError(
            "Solo se pueden fusionar categorías del mismo tipo "
            "(ingresos con ingresos, gastos con gastos)."
        )

    result = category_db.merge(source[0], target[0])

    if result is None:
        raise ValueError("La categoría seleccionada ya no existe.")

    return result