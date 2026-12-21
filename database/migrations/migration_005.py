"""Migración 005: movimientos recurrentes.

* recurring_rules: la regla (qué, cuánto, con qué frecuencia).
* recurring_occurrences: qué fechas programadas ya se han tratado. La clave
  (regla, fecha programada) impide que una misma repetición genere dos
  movimientos, aunque se abra la aplicación muchas veces o se edite el
  movimiento generado. `transaction_id` es NULL si la fecha se omitió
  (por ejemplo, un periodo en pausa).

Es idempotente (IF NOT EXISTS), como la migración 001: se puede volver a
ejecutar sobre una base de datos que ya tiene las tablas sin error ni
pérdida de datos (por ejemplo, en pruebas que «rebobinan» la versión).
"""

VERSION = 5
DESCRIPTION = "Movimientos recurrentes (reglas y repeticiones tratadas)"


def up(connection):

    connection.execute("""
        CREATE TABLE IF NOT EXISTS recurring_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
            frequency TEXT NOT NULL
                CHECK(frequency IN ('weekly', 'monthly', 'yearly')),
            start_date TEXT NOT NULL,
            end_date TEXT,
            is_active INTEGER NOT NULL DEFAULT 1
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS recurring_occurrences (
            rule_id INTEGER NOT NULL,
            scheduled_date TEXT NOT NULL,
            transaction_id INTEGER,
            PRIMARY KEY (rule_id, scheduled_date)
        )
    """)