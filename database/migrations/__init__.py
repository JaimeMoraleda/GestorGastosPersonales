"""Sistema de migraciones del esquema de SQLite.

La versión del esquema se guarda en ``PRAGMA user_version``. Cada migración
es un módulo ``migration_XXX.py`` con:

    VERSION      número entero, consecutivo
    DESCRIPTION  texto breve
    up(connection)  cambios a aplicar (sin hacer commit)

Reglas:
  * Nunca se borran ni reemplazan datos existentes.
  * Antes de migrar una base de datos con datos se crea una copia en
    data/backups/.
  * Cada migración se ejecuta en una transacción: si falla, se deshace
    entera y la versión no cambia.
"""

from database.backup import create_backup
from database.migrations import migration_001

# Añade aquí cada migración nueva, en orden.
MIGRATIONS = [
    migration_001,
]


class MigrationError(Exception):
    """Una migración ha fallado y se ha deshecho."""


def get_schema_version(connection):
    """Versión actual del esquema (0 = base de datos sin versionar)."""
    return connection.execute("PRAGMA user_version").fetchone()[0]


def get_latest_version():
    """Versión más alta disponible."""
    return max((m.VERSION for m in MIGRATIONS), default=0)


def _has_user_tables(connection):
    row = connection.execute("""
        SELECT 1 FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        LIMIT 1
    """).fetchone()

    return row is not None


def apply_migration(connection, migration):
    """Aplica una migración dentro de una transacción."""

    try:
        connection.execute("BEGIN")
        migration.up(connection)
        connection.execute(f"PRAGMA user_version = {int(migration.VERSION)}")
        connection.commit()

    except Exception as error:
        connection.rollback()
        raise MigrationError(
            f"La migración {migration.VERSION} "
            f"({migration.DESCRIPTION}) ha fallado: {error}"
        ) from error


def run_migrations(connection, database_path):
    """Aplica las migraciones pendientes. Devuelve las versiones aplicadas."""

    current = get_schema_version(connection)

    pending = sorted(
        (m for m in MIGRATIONS if m.VERSION > current),
        key=lambda m: m.VERSION
    )

    if not pending:
        return []

    # Si la base de datos ya tiene tablas (datos del usuario), se guarda
    # una copia antes de tocar nada.
    if _has_user_tables(connection):
        connection.commit()
        create_backup(database_path, f"antes_de_v{pending[-1].VERSION}")

    for migration in pending:
        apply_migration(connection, migration)

    return [m.VERSION for m in pending]