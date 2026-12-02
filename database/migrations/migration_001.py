"""Migración 001: esquema base (movimientos y presupuestos).

Es el punto de partida. Reconoce tanto las bases de datos nuevas como las
que ya existían antes de usar migraciones (por eso usa IF NOT EXISTS).
"""

import re
from datetime import datetime

VERSION = 1
DESCRIPTION = "Esquema base: movimientos y presupuestos"


def up(connection):

    connection.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            type TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL CHECK(amount > 0)
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            month TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            UNIQUE(category, month)
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_transactions_date
        ON transactions(date)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_transactions_type_category
        ON transactions(type, category)
    """)

    _normalize_legacy_dates(connection)


def _normalize_legacy_dates(connection):
    """Convierte 2026-1-5 en 2026-01-05 y 2026-1 en 2026-01."""

    iso_date = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    iso_month = re.compile(r"^\d{4}-\d{2}$")

    for row_id, value in connection.execute(
        "SELECT id, date FROM transactions"
    ).fetchall():
        if not iso_date.match(value):
            try:
                fixed = datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                continue
            connection.execute(
                "UPDATE transactions SET date = ? WHERE id = ?",
                (fixed, row_id)
            )

    for row_id, value in connection.execute(
        "SELECT id, month FROM budgets"
    ).fetchall():
        if not iso_month.match(value):
            try:
                fixed = datetime.strptime(value, "%Y-%m").strftime("%Y-%m")
            except ValueError:
                continue

            exists = connection.execute(
                "SELECT 1 FROM budgets WHERE category = ? AND month = ?",
                (connection.execute(
                    "SELECT category FROM budgets WHERE id = ?", (row_id,)
                ).fetchone()[0], fixed)
            ).fetchone()

            # Si ya hay un presupuesto en el mes normalizado, se deja como está
            if not exists:
                connection.execute(
                    "UPDATE budgets SET month = ? WHERE id = ?",
                    (fixed, row_id)
                )