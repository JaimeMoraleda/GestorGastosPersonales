"""Migración 003: tabla de categorías.

Crea ``categories`` (nombre, tipo, color, icono y si está activa) y la
rellena con las categorías que ya aparecen en los movimientos y en los
presupuestos. Los movimientos y presupuestos NO cambian: siguen guardando el
nombre de la categoría como texto.

La paleta está escrita aquí a propósito: una migración no debe depender de
código que pueda cambiar más adelante.
"""

VERSION = 3
DESCRIPTION = "Tabla de categorías"

_PALETTE = [
    "#4C78C9", "#2FA37A", "#E0674F", "#E0A030",
    "#8A6BC0", "#2AA3B8", "#D1679A", "#7A8794",
    "#6BAA3E", "#C9803A", "#3E8F9E", "#A85A7A",
]


def up(connection):

    connection.execute("""
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            color TEXT NOT NULL,
            icon TEXT NOT NULL DEFAULT '',
            is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
            UNIQUE(name, type)
        )
    """)

    found = connection.execute("""
        SELECT type, category FROM transactions
        WHERE type IN ('income', 'expense')
        UNION
        SELECT 'expense', category FROM budgets
        ORDER BY 1, 2 COLLATE NOCASE
    """).fetchall()

    used = {"income": 0, "expense": 0}

    for category_type, name in found:

        name = " ".join(str(name).split())

        if not name:
            continue

        color = _PALETTE[used[category_type] % len(_PALETTE)]

        # OR IGNORE: "ocio" y "Ocio" son la misma categoría (UNIQUE NOCASE)
        cursor = connection.execute(
            "INSERT OR IGNORE INTO categories (name, type, color) VALUES (?, ?, ?)",
            (name, category_type, color),
        )

        if cursor.rowcount:
            used[category_type] += 1