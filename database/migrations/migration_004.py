"""Migración 004: categorías por defecto.

Añade a la tabla ``categories`` las categorías que la aplicación ofrecía
siempre (Salario, Alimentación...) y que todavía no estén. Se ejecuta una
sola vez: si después eliminas una de ellas, no vuelve a aparecer.

Los nombres y la paleta están escritos aquí a propósito: una migración no
debe depender de código que pueda cambiar más adelante.
"""

VERSION = 4
DESCRIPTION = "Categorías por defecto"

_PALETTE = [
    "#4C78C9", "#2FA37A", "#E0674F", "#E0A030",
    "#8A6BC0", "#2AA3B8", "#D1679A", "#7A8794",
    "#6BAA3E", "#C9803A", "#3E8F9E", "#A85A7A",
]

_DEFAULTS = {
    "income": ["Salario", "Beca", "Regalo", "Inversiones", "Otros"],
    "expense": [
        "Alimentación", "Transporte", "Vivienda", "Ocio",
        "Salud", "Educación", "Suscripciones", "Otros",
    ],
}


def up(connection):

    for category_type, defaults in _DEFAULTS.items():

        existing = [
            row[0] for row in connection.execute(
                "SELECT name FROM categories WHERE type = ?", (category_type,)
            )
        ]

        # casefold (no NOCASE de SQLite) para reconocer también "EDUCACIÓN"
        known = {name.casefold() for name in existing}
        count = len(existing)

        for name in defaults:

            if name.casefold() in known:
                continue

            connection.execute(
                "INSERT INTO categories (name, type, color) VALUES (?, ?, ?)",
                (name, category_type, _PALETTE[count % len(_PALETTE)]),
            )

            known.add(name.casefold())
            count += 1