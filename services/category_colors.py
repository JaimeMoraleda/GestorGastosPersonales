
"""Lectura de los colores guardados para las categorías."""

import sqlite3

from database import db


def get_color_maps():
    """
    Devuelve los colores guardados separados por tipo de categoría.

    Formato:
    {
        "income": {"salario": "#2FA37A"},
        "expense": {"ocio": "#4C78C9"}
    }

    Incluye categorías archivadas y no modifica la base de datos.
    """

    maps = {
        "income": {},
        "expense": {},
    }

    connection = db.connect()

    try:
        rows = connection.execute(
            """
            SELECT name, type, color
            FROM categories
            """
        ).fetchall()

        for row in rows:
            name = row[0]
            category_type = row[1]
            color = row[2]

            if category_type not in maps or name is None:
                continue

            normalized_name = str(name).strip().casefold()

            if not normalized_name:
                continue

            if color is None or not str(color).strip():
                stored_color = None
            else:
                stored_color = str(color).strip()

            maps[category_type][normalized_name] = stored_color

        return maps

    except sqlite3.OperationalError as error:
        # Si la tabla todavía no existe, devolvemos mapas vacíos.
        if "no such table" in str(error).lower():
            return maps
        raise

    finally:
        connection.close()


def stored_color(color_map, name):
    """Busca el color de una categoría ignorando mayúsculas y espacios."""

    if not name:
        return None

    normalized_name = str(name).strip().casefold()

    if not normalized_name:
        return None

    return color_map.get(normalized_name)
