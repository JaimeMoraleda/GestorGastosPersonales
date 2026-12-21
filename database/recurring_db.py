"""Acceso a las tablas de movimientos recurrentes (nivel bajo).

Las operaciones que tocan varias tablas se hacen en una sola transacción.
"""

from database import db

COLUMNS = (
    "id, type, category, description, amount_cents, "
    "frequency, start_date, end_date, is_active"
)


def _record(connection, rule_id, dates):
    """Marca fechas como tratadas sin movimiento (omitidas)."""

    connection.executemany(
        "INSERT OR IGNORE INTO recurring_occurrences (rule_id, scheduled_date) "
        "VALUES (?, ?)",
        [(rule_id, scheduled) for scheduled in dates],
    )


def get_rule(rule_id):
    connection = db.connect()

    try:
        return connection.execute(
            f"SELECT {COLUMNS} FROM recurring_rules WHERE id = ?", (rule_id,)
        ).fetchone()
    finally:
        connection.close()


def get_rules(include_inactive=True):
    query = f"SELECT {COLUMNS} FROM recurring_rules"

    if not include_inactive:
        query += " WHERE is_active = 1"

    connection = db.connect()

    try:
        return connection.execute(query + " ORDER BY id ASC").fetchall()
    finally:
        connection.close()


def insert_rule(kind, category, description, amount_cents, frequency,
                start_date, end_date, skipped_dates=()):
    """Crea una regla y, en la misma transacción, marca como omitidas las
    fechas pasadas (para no rellenar el historial)."""

    connection = db.connect()

    try:
        cursor = connection.execute(
            "INSERT INTO recurring_rules "
            "(type, category, description, amount_cents, frequency, "
            "start_date, end_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kind, category, description, amount_cents, frequency,
             start_date, end_date),
        )
        rule_id = cursor.lastrowid

        _record(connection, rule_id, skipped_dates)

        connection.commit()
        return rule_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_rule(rule_id, kind, category, description, amount_cents, frequency,
                start_date, end_date, skipped_dates=()):
    """Modifica una regla. Devuelve False si no existe."""

    connection = db.connect()

    try:
        cursor = connection.execute(
            "UPDATE recurring_rules SET type = ?, category = ?, "
            "description = ?, amount_cents = ?, frequency = ?, "
            "start_date = ?, end_date = ? WHERE id = ?",
            (kind, category, description, amount_cents, frequency,
             start_date, end_date, rule_id),
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        _record(connection, rule_id, skipped_dates)

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def set_active(rule_id, active, skipped_dates=()):
    """Activa o pausa una regla (y omite fechas si se indican)."""

    connection = db.connect()

    try:
        cursor = connection.execute(
            "UPDATE recurring_rules SET is_active = ? WHERE id = ?",
            (1 if active else 0, rule_id),
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        _record(connection, rule_id, skipped_dates)

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_rule(rule_id):
    """Elimina la regla y sus repeticiones. Los movimientos ya generados se
    conservan (son parte del historial)."""

    connection = db.connect()

    try:
        connection.execute(
            "DELETE FROM recurring_occurrences WHERE rule_id = ?", (rule_id,)
        )
        cursor = connection.execute(
            "DELETE FROM recurring_rules WHERE id = ?", (rule_id,)
        )
        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_recorded_dates(rule_id):
    """Fechas programadas ya tratadas (generadas u omitidas)."""

    connection = db.connect()

    try:
        return {
            row[0] for row in connection.execute(
                "SELECT scheduled_date FROM recurring_occurrences WHERE rule_id = ?",
                (rule_id,),
            )
        }
    finally:
        connection.close()


def record_skipped(rule_id, dates):
    connection = db.connect()

    try:
        _record(connection, rule_id, dates)
        connection.commit()
    finally:
        connection.close()


def generate(rule_id, scheduled_date):
    """Crea el movimiento de una repetición. Devuelve su ID, o None si esa
    fecha ya estaba tratada o la regla no existe.

    Registrar la repetición y crear el movimiento ocurre en una sola
    transacción: si algo falla, no queda ni lo uno ni lo otro, así que
    nunca puede haber un movimiento sin registrar (duplicado al reintentar)
    ni una repetición registrada sin movimiento.
    """

    connection = db.connect()

    try:
        rule = connection.execute(
            "SELECT type, category, description, amount_cents "
            "FROM recurring_rules WHERE id = ?", (rule_id,)
        ).fetchone()

        if rule is None:
            return None

        cursor = connection.execute(
            "INSERT OR IGNORE INTO recurring_occurrences (rule_id, scheduled_date) "
            "VALUES (?, ?)", (rule_id, scheduled_date),
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        kind, category, description, cents = rule

        transaction = connection.execute(
            "INSERT INTO transactions "
            "(date, type, category, description, amount_cents) "
            "VALUES (?, ?, ?, ?, ?)",
            (scheduled_date, kind, category, description, cents),
        )

        connection.execute(
            "UPDATE recurring_occurrences SET transaction_id = ? "
            "WHERE rule_id = ? AND scheduled_date = ?",
            (transaction.lastrowid, rule_id, scheduled_date),
        )

        connection.commit()
        return transaction.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()