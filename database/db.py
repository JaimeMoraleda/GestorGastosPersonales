
import sqlite3
from pathlib import Path


# Ruta donde se guardará la base de datos
DATABASE_PATH = Path(__file__).resolve().parent.parent / "data" / "expenses.db"


def connect():
    """Establece la conexión con la base de datos."""
    return sqlite3.connect(DATABASE_PATH)


def initialize_database():
    """Crea la base de datos y la tabla si todavía no existen."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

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

        connection.commit()

    finally:
        connection.close()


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

        transactions = cursor.fetchall()

        return transactions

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

        summary = cursor.fetchall()

        return summary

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

        expenses = cursor.fetchall()

        return expenses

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

        transactions = cursor.fetchall()

        return transactions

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
            query += " AND description LIKE ?"
            parameters.append(f"%{search_text}%")

        query += " ORDER BY date DESC, id DESC"

        cursor.execute(query, parameters)

        return cursor.fetchall()

    finally:
        connection.close()


def get_transaction_categories():
    """Devuelve las categorías utilizadas en los movimientos."""

    connection = connect()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT DISTINCT category
            FROM transactions
            ORDER BY category ASC
        """)

        return [row[0] for row in cursor.fetchall()]

    finally:
        connection.close()
