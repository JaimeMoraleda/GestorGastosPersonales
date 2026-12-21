
"""Sistema de migraciones del esquema de SQLite."""

from database.backup import create_backup
from database.migrations import migration_001, migration_002, migration_003, migration_004, migration_005


MIGRATIONS = [
    migration_001,
    migration_002,
    migration_003,
    migration_004,
    migration_005,
]


class MigrationError(Exception):
    """Una migración ha fallado y se ha deshecho."""


def get_schema_version(connection):
    """Devuelve la versión actual del esquema."""

    return connection.execute("PRAGMA user_version").fetchone()[0]


def get_latest_version():
    """Devuelve la versión más alta disponible."""

    return max((migration.VERSION for migration in MIGRATIONS), default=0)


def _has_user_tables(connection):
    row = connection.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        LIMIT 1
    """).fetchone()

    return row is not None


def apply_migration(connection, migration):
    """Aplica una migración dentro de una transacción."""

    try:
        connection.execute("BEGIN")
        migration.up(connection)
        connection.execute(
            f"PRAGMA user_version = {int(migration.VERSION)}"
        )
        connection.commit()

    except Exception as error:
        connection.rollback()
        raise MigrationError(
            f"La migración {migration.VERSION} "
            f"({migration.DESCRIPTION}) ha fallado: {error}"
        ) from error


def run_migrations(connection, database_path):
    """Aplica las migraciones pendientes."""

    current = get_schema_version(connection)

    pending = sorted(
        (
            migration
            for migration in MIGRATIONS
            if migration.VERSION > current
        ),
        key=lambda migration: migration.VERSION
    )

    if not pending:
        return []

    if _has_user_tables(connection):
        connection.commit()
        create_backup(
            database_path,
            f"antes_de_v{pending[0].VERSION}"
        )

    for migration in pending:
        apply_migration(connection, migration)

    return [migration.VERSION for migration in pending]
