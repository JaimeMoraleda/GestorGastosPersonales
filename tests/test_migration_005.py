import sqlite3
from pathlib import Path

from database import db, migrations
from database.backup import list_backups
from tests.base import DatabaseTestCase


def tables():
    connection = db.connect()
    try:
        return {r[0] for r in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        connection.close()


class Migration005Tests(DatabaseTestCase):

    def test_tables_exist_and_version_is_current(self):
        self.assertIn("recurring_rules", tables())
        self.assertIn("recurring_occurrences", tables())
        connection = db.connect()
        try:
            self.assertEqual(
                migrations.get_schema_version(connection),
                migrations.get_latest_version())
        finally:
            connection.close()

    def test_upgrading_from_v4_keeps_data_and_makes_a_backup(self):
        # Se simula una base de datos en la versión 4 con datos
        connection = db.connect()
        try:
            connection.execute("DROP TABLE recurring_rules")
            connection.execute("DROP TABLE recurring_occurrences")
            connection.execute(
                "INSERT INTO transactions (date,type,category,description,amount_cents)"
                " VALUES ('2026-03-01','expense','Ocio','cine',1000)")
            connection.execute("PRAGMA user_version = 4")
            connection.commit()
        finally:
            connection.close()

        before = len(list_backups(db.DATABASE_PATH))
        db.initialize_database()

        self.assertIn("recurring_rules", tables())
        self.assertEqual(len(db.get_transactions()), 1)
        self.assertEqual(len(list_backups(db.DATABASE_PATH)), before + 1)

    def test_constraints_reject_bad_rows(self):
        connection = db.connect()
        try:
            for sql in (
                "INSERT INTO recurring_rules (type,category,amount_cents,frequency,start_date) VALUES ('raro','X',100,'monthly','2026-01-01')",
                "INSERT INTO recurring_rules (type,category,amount_cents,frequency,start_date) VALUES ('expense','X',0,'monthly','2026-01-01')",
                "INSERT INTO recurring_rules (type,category,amount_cents,frequency,start_date) VALUES ('expense','X',100,'daily','2026-01-01')",
            ):
                with self.subTest(sql=sql[-40:]):
                    with self.assertRaises(sqlite3.IntegrityError):
                        connection.execute(sql)
        finally:
            connection.close()

    def test_an_occurrence_can_only_be_recorded_once(self):
        connection = db.connect()
        try:
            connection.execute("INSERT INTO recurring_occurrences (rule_id, scheduled_date) VALUES (1, '2026-01-01')")
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO recurring_occurrences (rule_id, scheduled_date) VALUES (1, '2026-01-01')")
        finally:
            connection.close()

class Migration005IsIdempotentTests(DatabaseTestCase):
    """Una prueba antigua 'rebobina' el número de versión sin borrar las tablas
    que crearon las migraciones posteriores: volver a migrar no debe fallar."""

    def _rewind(self, version):
        connection = db.connect()
        try:
            connection.execute(f"PRAGMA user_version = {version}")
            connection.commit()
        finally:
            connection.close()

    def test_rewinding_to_version_4_and_migrating_again_does_not_fail(self):
        # Solo se rebobina a la 4: así solo se vuelve a ejecutar ESTA migración
        # (las anteriores no tienen por qué poder repetirse).
        self._rewind(4)
        db.initialize_database()

        connection = db.connect()
        try:
            self.assertEqual(
                migrations.get_schema_version(connection),
                migrations.get_latest_version())
        finally:
            connection.close()

    def test_running_it_twice_in_a_row_is_harmless(self):
        for _ in range(3):
            self._rewind(4)
            db.initialize_database()

        connection = db.connect()
        try:
            names = {r[0] for r in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            connection.close()

        self.assertIn("recurring_rules", names)
        self.assertIn("recurring_occurrences", names)

    def test_existing_rules_survive_a_second_run(self):
        connection = db.connect()
        try:
            connection.execute(
                "INSERT INTO recurring_rules (type,category,description,amount_cents,"
                "frequency,start_date) VALUES ('expense','Vivienda','Alquiler',60000,'monthly','2026-01-01')")
            connection.execute(
                "INSERT INTO recurring_occurrences (rule_id, scheduled_date, transaction_id) "
                "VALUES (1, '2026-01-01', 7)")
            connection.commit()
        finally:
            connection.close()

        self._rewind(4)
        db.initialize_database()

        connection = db.connect()
        try:
            self.assertEqual(
                connection.execute("SELECT description, amount_cents FROM recurring_rules").fetchall(),
                [("Alquiler", 60000)])
            self.assertEqual(
                connection.execute("SELECT rule_id, scheduled_date, transaction_id FROM recurring_occurrences").fetchall(),
                [(1, "2026-01-01", 7)])
        finally:
            connection.close()
