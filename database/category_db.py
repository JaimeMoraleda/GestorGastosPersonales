"""Acceso a la tabla ``categories`` (nivel bajo, sin reglas de negocio).

Los movimientos, presupuestos y movimientos recurrentes guardan el nombre de
la categoría como texto, así que renombrar o fusionar también actualiza esas
tablas. Cada operación que toca varias tablas se hace en una sola
transacción: o se aplica entera o no se aplica.

Los nombres se comparan sin distinguir mayúsculas con ``casefold`` de Python
(una función registrada en SQLite). El ordenamiento NOCASE de SQLite solo
entiende ASCII: no veía «EDUCACIÓN» como «Educación».
"""

from database import db

COLUMNS = "id, name, type, color, icon, is_active"


def _fold(value):
    return value.casefold() if isinstance(value, str) else value


def _connect():
    """Conexión con la función `casefold(texto)` disponible en las consultas."""

    connection = db.connect()
    connection.create_function("casefold", 1, _fold, deterministic=True)

    return connection


def get_all(transaction_type=None, include_inactive=False):
    """Filas (id, nombre, tipo, color, icono, activa)."""

    query = f"SELECT {COLUMNS} FROM categories WHERE 1 = 1"
    parameters = []

    if transaction_type:
        query += " AND type = ?"
        parameters.append(transaction_type)

    if not include_inactive:
        query += " AND is_active = 1"

    query += " ORDER BY id ASC"

    connection = _connect()

    try:
        return connection.execute(query, parameters).fetchall()
    finally:
        connection.close()


def get_by_id(category_id):
    connection = _connect()

    try:
        return connection.execute(
            f"SELECT {COLUMNS} FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
    finally:
        connection.close()


def insert(name, category_type, color, icon):
    connection = _connect()

    try:
        cursor = connection.execute(
            "INSERT INTO categories (name, type, color, icon) VALUES (?, ?, ?, ?)",
            (name, category_type, color, icon),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def set_active(category_id, active):
    connection = _connect()

    try:
        cursor = connection.execute(
            "UPDATE categories SET is_active = ? WHERE id = ?",
            (1 if active else 0, category_id),
        )
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()


def delete(category_id):
    connection = _connect()

    try:
        cursor = connection.execute(
            "DELETE FROM categories WHERE id = ?", (category_id,)
        )
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()


def count_usage(category_type, name):
    """(movimientos, presupuestos) que usan esta categoría."""

    connection = _connect()

    try:
        transactions = connection.execute(
            "SELECT COUNT(*) FROM transactions "
            "WHERE type = ? AND casefold(category) = ?",
            (category_type, _fold(name)),
        ).fetchone()[0]

        budgets = 0

        if category_type == "expense":
            budgets = connection.execute(
                "SELECT COUNT(*) FROM budgets WHERE casefold(category) = ?",
                (_fold(name),),
            ).fetchone()[0]

        return transactions, budgets

    finally:
        connection.close()


def count_recurring(category_type, name):
    """Movimientos recurrentes (reglas) que usan esta categoría."""

    connection = _connect()

    try:
        return connection.execute(
            "SELECT COUNT(*) FROM recurring_rules "
            "WHERE type = ? AND casefold(category) = ?",
            (category_type, _fold(name)),
        ).fetchone()[0]

    finally:
        connection.close()


def update(category_id, name, color, icon):
    """Cambia nombre, color e icono. Si el nombre cambia, actualiza también
    los movimientos y presupuestos que lo usaban (todo en una transacción).

    Devuelve False si la categoría no existe.
    """

    connection = _connect()

    try:
        row = connection.execute(
            "SELECT name, type FROM categories WHERE id = ?", (category_id,)
        ).fetchone()

        if row is None:
            return False

        old_name, category_type = row

        connection.execute(
            "UPDATE categories SET name = ?, color = ?, icon = ? WHERE id = ?",
            (name, color, icon, category_id),
        )

        if name != old_name:
            connection.execute(
                "UPDATE transactions SET category = ? "
                "WHERE type = ? AND casefold(category) = ?",
                (name, category_type, _fold(old_name)),
            )

            connection.execute(
                "UPDATE recurring_rules SET category = ? "
                "WHERE type = ? AND casefold(category) = ?",
                (name, category_type, _fold(old_name)),
            )

            if category_type == "expense":
                connection.execute(
                    "UPDATE budgets SET category = ? "
                    "WHERE casefold(category) = ?",
                    (name, _fold(old_name)),
                )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def merge(source_id, target_id):
    """Fusiona `source` en `target` (en una sola transacción).

    * Los movimientos de la origen pasan a la destino.
    * Los presupuestos de la origen pasan a la destino; si la destino ya
      tenía presupuesto ese mes, los importes se suman (en céntimos).
    * La categoría origen se elimina.

    Devuelve un diccionario con lo que se ha movido, o None si alguna de
    las dos categorías no existe.
    """

    connection = _connect()

    try:
        source = connection.execute(
            "SELECT name, type FROM categories WHERE id = ?", (source_id,)
        ).fetchone()
        target = connection.execute(
            "SELECT name, type FROM categories WHERE id = ?", (target_id,)
        ).fetchone()

        if source is None or target is None:
            return None

        source_name, category_type = source
        target_name = target[0]

        moved = connection.execute(
            "UPDATE transactions SET category = ? "
            "WHERE type = ? AND casefold(category) = ?",
            (target_name, category_type, _fold(source_name)),
        ).rowcount

        connection.execute(
            "UPDATE recurring_rules SET category = ? "
            "WHERE type = ? AND casefold(category) = ?",
            (target_name, category_type, _fold(source_name)),
        )

        budgets_moved = 0
        budgets_summed = 0

        if category_type == "expense":

            source_budgets = connection.execute(
                "SELECT id, month, amount_cents FROM budgets "
                "WHERE casefold(category) = ?",
                (_fold(source_name),),
            ).fetchall()

            for budget_id, month, cents in source_budgets:

                existing = connection.execute(
                    "SELECT id FROM budgets "
                    "WHERE casefold(category) = ? AND month = ?",
                    (_fold(target_name), month),
                ).fetchone()

                if existing:
                    connection.execute(
                        "UPDATE budgets SET amount_cents = amount_cents + ? "
                        "WHERE id = ?",
                        (cents, existing[0]),
                    )
                    connection.execute(
                        "DELETE FROM budgets WHERE id = ?", (budget_id,)
                    )
                    budgets_summed += 1
                else:
                    connection.execute(
                        "UPDATE budgets SET category = ? WHERE id = ?",
                        (target_name, budget_id),
                    )
                    budgets_moved += 1

        connection.execute("DELETE FROM categories WHERE id = ?", (source_id,))

        connection.commit()

        return {
            "transactions": moved,
            "budgets_moved": budgets_moved,
            "budgets_summed": budgets_summed,
            "target": target_name,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()