"""Migración 002: importes en céntimos enteros.

Sustituye la columna REAL ``amount`` por ``amount_cents`` (INTEGER) en
``transactions`` y ``budgets``. Así las sumas son exactas.

SQLite no permite cambiar el tipo de una columna, por eso se reconstruye
cada tabla: se crea la nueva, se copian los datos convirtiéndolos y se
sustituye la antigua. Todo ocurre dentro de la transacción de la migración.
"""

VERSION = 2
DESCRIPTION = "Importes en céntimos enteros"

# Mínimo 1 céntimo: un importe antiguo como 0.004 no debe romper el CHECK
_TO_CENTS = "MAX(1, CAST(ROUND(amount * 100) AS INTEGER))"


def _get_sequence(connection, table):
    row = connection.execute(
        "SELECT seq FROM sqlite_sequence WHERE name = ?", (table,)
    ).fetchone()

    return row[0] if row else 0


def _restore_sequence(connection, table, sequence):
    """Evita que se reutilicen IDs de filas eliminadas."""

    connection.execute(
        "UPDATE sqlite_sequence SET seq = MAX(seq, ?) WHERE name = ?",
        (sequence, table)
    )


def up(connection):

    transactions_seq = _get_sequence(connection, "transactions")
    budgets_seq = _get_sequence(connection, "budgets")

    # ---- transactions
    connection.execute("""
        CREATE TABLE transactions_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            type TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0)
        )
    """)

    connection.execute(f"""
        INSERT INTO transactions_new
            (id, date, type, category, description, amount_cents)
        SELECT id, date, type, category, description, {_TO_CENTS}
        FROM transactions
    """)

    connection.execute("DROP TABLE transactions")
    connection.execute("ALTER TABLE transactions_new RENAME TO transactions")

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_transactions_date
        ON transactions(date)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_transactions_type_category
        ON transactions(type, category)
    """)

    # ---- budgets
    connection.execute("""
        CREATE TABLE budgets_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            month TEXT NOT NULL,
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
            UNIQUE(category, month)
        )
    """)

    connection.execute(f"""
        INSERT INTO budgets_new (id, category, month, amount_cents)
        SELECT id, category, month, {_TO_CENTS}
        FROM budgets
    """)

    connection.execute("DROP TABLE budgets")
    connection.execute("ALTER TABLE budgets_new RENAME TO budgets")

    _restore_sequence(connection, "transactions", transactions_seq)
    _restore_sequence(connection, "budgets", budgets_seq)