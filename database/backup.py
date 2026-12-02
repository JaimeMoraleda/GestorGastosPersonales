"""Copias de seguridad de la base de datos SQLite (nivel bajo)."""

import re
import sqlite3
from datetime import datetime
from pathlib import Path


def get_backup_dir(database_path):
    """Carpeta donde se guardan las copias: data/backups/."""
    return Path(database_path).parent / "backups"


def create_backup(database_path, label="manual"):
    """Crea una copia consistente de la base de datos y devuelve su ruta.

    Usa la API de copia de SQLite, que es segura aunque la base de datos
    esté abierta en otra conexión.
    """

    database_path = Path(database_path)
    backup_dir = get_backup_dir(database_path)
    backup_dir.mkdir(parents=True, exist_ok=True)

    safe_label = re.sub(r"[^A-Za-z0-9_-]+", "_", label).strip("_") or "manual"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    target = backup_dir / f"{database_path.stem}_{safe_label}_{stamp}.db"

    source = sqlite3.connect(database_path)
    destination = sqlite3.connect(target)

    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()

    return target


def list_backups(database_path):
    """Lista las copias existentes, de la más antigua a la más reciente."""

    backup_dir = get_backup_dir(database_path)

    if not backup_dir.exists():
        return []

    return sorted(backup_dir.glob("*.db"))