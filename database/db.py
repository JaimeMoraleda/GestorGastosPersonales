<<<<<<< HEAD
import re
import sqlite3
from datetime import datetime
from pathlib import Path


# Ruta donde se guardará la base de datos.
# (Los tests la sustituyen por una base de datos temporal.)
=======

import sqlite3
from pathlib import Path


# Ruta donde se guardará la base de datos
>>>>>>> origin/main
DATABASE_PATH = Path(__file__).resolve().parent.parent / "data" / "expenses.db"


def connect():
    """Establece la conexión con la base de datos."""
    return sqlite3.connect(DATABASE_PATH)


<<<<<<< HEAD
def _escape_like(text):
    """Escapa los comodines de LIKE para buscar el texto literalmente."""
    return (
        text.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
    )


def initialize_database():
    """Crea las tablas si todavía no existen y normaliza datos antiguos."""

    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
=======
def initialize_database():
    """Crea la base de datos y la tabla si todavía no existen."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
>>>>>>> origin/main

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                amount REAL NOT NULL CHECK(amount > 0)
            )
        """)

<<<<<<< HEAD
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                month TEXT NOT NULL,
                amount REAL NOT NULL CHECK(amount > 0),
                UNIQUE(category, month)
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_date
            ON transactions(date)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_type_category
            ON transactions(type, category)
        """)

        _normalize_legacy_dates(cursor)

=======
>>>>>>> origin/main
        connection.commit()

    finally:
        connection.close()


<<<<<<< HEAD
def _normalize_legacy_dates(cursor):
    """Convierte fechas como 2026-1-5 a 2026-01-05 y meses 2026-1 a 2026-01.

    Las comparaciones y los informes mensuales trabajan con texto ISO, así
    que una fecha sin ceros delante quedaría fuera de los resultados.
    """

    iso_date = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    iso_month = re.compile(r"^\d{4}-\d{2}$")

    for row_id, value in cursor.execute(
        "SELECT id, date FROM transactions"
    ).fetchall():
        if not iso_date.match(value):
            try:
                fixed = datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                continue
            cursor.execute(
                "UPDATE transactions SET date = ? WHERE id = ?",
                (fixed, row_id)
            )

    for row_id, value in cursor.execute(
        "SELECT id, month FROM budgets"
    ).fetchall():
        if not iso_month.match(value):
            try:
                fixed = datetime.strptime(value, "%Y-%m").strftime("%Y-%m")
            except ValueError:
                continue
            try:
                cursor.execute(
                    "UPDATE budgets SET month = ? WHERE id = ?",
                    (fixed, row_id)
                )
            except sqlite3.IntegrityError:
                # Ya existe un presupuesto con la fecha normalizada
                pass


# --------------------------------------------------
# MOVIMIENTOS
# --------------------------------------------------

=======
>>>>>>> origin/main
def add_transaction(date, transaction_type, category, description, amount):
    """Guarda un ingreso o gasto en la base de datos."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO transactions
            (date, type, category, description, amount)
            VALUES (?, ?, ?, ?, ?)
        """, (date, transaction_type, category, description, amount))

        connection.commit()

<<<<<<< HEAD
        return cursor.lastrowid

=======
>>>>>>> origin/main
    finally:
        connection.close()


def get_transactions():
    """Devuelve todos los movimientos registrados."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT * FROM transactions
            ORDER BY date DESC, id DESC
        """)

<<<<<<< HEAD
        return cursor.fetchall()

    finally:
        connection.close()


def get_transaction(transaction_id):
    """Devuelve un movimiento por su ID (o None si no existe)."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT * FROM transactions WHERE id = ?",
            (transaction_id,)
        )

        return cursor.fetchone()
=======
        transactions = cursor.fetchall()

        return transactions
>>>>>>> origin/main

    finally:
        connection.close()


def get_summary():
    """Calcula el total de ingresos y gastos."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT type, SUM(amount)
            FROM transactions
            GROUP BY type
        """)

<<<<<<< HEAD
        return cursor.fetchall()
=======
        summary = cursor.fetchall()

        return summary
>>>>>>> origin/main

    finally:
        connection.close()


def get_expenses_by_category():
    """Calcula cuánto se ha gastado en cada categoría."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT category, SUM(amount)
            FROM transactions
            WHERE type = 'expense'
            GROUP BY category
            ORDER BY SUM(amount) DESC
        """)

<<<<<<< HEAD
        return cursor.fetchall()
=======
        expenses = cursor.fetchall()

        return expenses
>>>>>>> origin/main

    finally:
        connection.close()


def delete_transaction(transaction_id):
    """Elimina un movimiento mediante su ID."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM transactions WHERE id = ?",
            (transaction_id,)
        )

        deleted_rows = cursor.rowcount
<<<<<<< HEAD
=======

>>>>>>> origin/main
        connection.commit()

        return deleted_rows

    finally:
        connection.close()


def update_transaction(
    transaction_id,
    transaction_date,
    transaction_type,
    category,
    description,
    amount
):
    """Actualiza los datos de un movimiento existente."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE transactions
            SET date = ?,
                type = ?,
                category = ?,
                description = ?,
                amount = ?
            WHERE id = ?
        """, (
            transaction_date,
            transaction_type,
            category,
            description,
            amount,
            transaction_id
        ))

        updated_rows = cursor.rowcount
<<<<<<< HEAD
=======

>>>>>>> origin/main
        connection.commit()

        return updated_rows

    finally:
        connection.close()


def get_transactions_by_date(start_date, end_date):
    """Devuelve los movimientos comprendidos entre dos fechas."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM transactions
            WHERE date BETWEEN ? AND ?
            ORDER BY date DESC, id DESC
        """, (start_date, end_date))

<<<<<<< HEAD
        return cursor.fetchall()
=======
        transactions = cursor.fetchall()

        return transactions
>>>>>>> origin/main

    finally:
        connection.close()


def get_filtered_transactions(
    transaction_type=None,
    category=None,
    start_date=None,
    end_date=None,
    search_text=None
):
    """Devuelve movimientos aplicando los filtros seleccionados."""

    connection = connect()

    try:
        cursor = connection.cursor()

        query = "SELECT * FROM transactions WHERE 1=1"
        parameters = []

        if transaction_type:
            query += " AND type = ?"
            parameters.append(transaction_type)

        if category:
            query += " AND category = ?"
            parameters.append(category)

        if start_date:
            query += " AND date >= ?"
            parameters.append(start_date)

        if end_date:
            query += " AND date <= ?"
            parameters.append(end_date)

        if search_text:
<<<<<<< HEAD
            # ESCAPE evita que % y _ escritos por el usuario actúen de comodín
            query += " AND description LIKE ? ESCAPE '\\'"
            parameters.append(f"%{_escape_like(search_text)}%")
=======
            query += " AND description LIKE ?"
            parameters.append(f"%{search_text}%")
>>>>>>> origin/main

        query += " ORDER BY date DESC, id DESC"

        cursor.execute(query, parameters)

        return cursor.fetchall()

    finally:
        connection.close()


<<<<<<< HEAD
# --------------------------------------------------
# CATEGORÍAS
# --------------------------------------------------

def get_transaction_categories(transaction_type=None):
    """Devuelve las categorías usadas en los movimientos.

    Sin argumentos devuelve las de ingresos y gastos. Con
    ``transaction_type`` ("income" o "expense") solo las de ese tipo.
    """

    connection = connect()

    try:
        cursor = connection.cursor()

        if transaction_type:
            cursor.execute("""
                SELECT DISTINCT category
                FROM transactions
                WHERE type = ?
                ORDER BY category ASC
            """, (transaction_type,))
        else:
            cursor.execute("""
                SELECT DISTINCT category
                FROM transactions
                ORDER BY category ASC
            """)

        return [row[0] for row in cursor.fetchall()]

    finally:
        connection.close()


def get_budget_categories():
    """Devuelve las categorías que ya tienen algún presupuesto."""
=======
def get_transaction_categories():
    """Devuelve las categorías utilizadas en los movimientos."""
>>>>>>> origin/main

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT DISTINCT category
<<<<<<< HEAD
            FROM budgets
=======
            FROM transactions
>>>>>>> origin/main
            ORDER BY category ASC
        """)

        return [row[0] for row in cursor.fetchall()]

    finally:
        connection.close()
<<<<<<< HEAD


# --------------------------------------------------
# INFORMES Y ESTADÍSTICAS
# --------------------------------------------------

def get_expenses_by_category_and_month(month):
    """Calcula los gastos de cada categoría durante un mes."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT category, SUM(amount)
            FROM transactions
            WHERE type = 'expense'
              AND substr(date, 1, 7) = ?
            GROUP BY category
            ORDER BY category ASC
        """, (month,))

        return cursor.fetchall()

    finally:
        connection.close()


def get_monthly_totals():
    """Devuelve (mes, tipo, total) de todos los meses con movimientos."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT substr(date, 1, 7) AS month, type, SUM(amount)
            FROM transactions
            GROUP BY month, type
            ORDER BY month ASC
        """)

        return cursor.fetchall()

    finally:
        connection.close()


# --------------------------------------------------
# PRESUPUESTOS
# --------------------------------------------------

def add_budget(category, month, amount):
    """Crea un presupuesto o actualiza el existente."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO budgets (category, month, amount)
            VALUES (?, ?, ?)
            ON CONFLICT(category, month)
            DO UPDATE SET amount = excluded.amount
        """, (category, month, amount))

        connection.commit()

    finally:
        connection.close()


def get_budget(budget_id):
    """Devuelve un presupuesto por su ID (o None si no existe)."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, category, month, amount
            FROM budgets
            WHERE id = ?
        """, (budget_id,))

        return cursor.fetchone()

    finally:
        connection.close()


def get_budgets(month=None):
    """Devuelve todos los presupuestos o los de un mes concreto."""

    connection = connect()

    try:
        cursor = connection.cursor()

        if month:
            cursor.execute("""
                SELECT id, category, month, amount
                FROM budgets
                WHERE month = ?
                ORDER BY category ASC
            """, (month,))
        else:
            cursor.execute("""
                SELECT id, category, month, amount
                FROM budgets
                ORDER BY month DESC, category ASC
            """)

        return cursor.fetchall()

    finally:
        connection.close()


def update_budget(budget_id, category, month, amount):
    """Modifica un presupuesto existente."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE budgets
            SET category = ?,
                month = ?,
                amount = ?
            WHERE id = ?
        """, (category, month, amount, budget_id))

        updated_rows = cursor.rowcount
        connection.commit()

        return updated_rows

    finally:
        connection.close()


def delete_budget(budget_id):
    """Elimina un presupuesto mediante su identificador."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM budgets WHERE id = ?",
            (budget_id,)
        )

        deleted_rows = cursor.rowcount
        connection.commit()

        return deleted_rows

    finally:
        connection.close()
=======
>>>>>>> origin/main
