import unittest
from datetime import date

from database import db
from services import recurring_manager as rm
from tests.base import DatabaseTestCase
from ui.startup_logic import MAX_DETAIL_LINES, TITLE, startup_message

D = date.fromisoformat


def empty(**changes):
    summary = {"created": 0, "skipped": 0, "rules": 0, "details": [], "errors": []}
    summary.update(changes)
    return summary


class StartupMessageTests(unittest.TestCase):

    def test_nothing_to_report_shows_nothing(self):
        self.assertIsNone(startup_message(empty()))
        self.assertIsNone(startup_message({}))

    def test_one_transaction(self):
        title, text, level = startup_message(empty(created=1, details=[("Alquiler", 1)]))
        self.assertEqual((title, level), (TITLE, "info"))
        self.assertEqual(text.splitlines()[0], "Se ha creado 1 movimiento recurrente.")
        self.assertIn("  • Alquiler", text)
        self.assertNotIn("×", text)

    def test_several_transactions_and_repetitions(self):
        _, text, _ = startup_message(empty(created=4, details=[("Alquiler", 3), ("Gimnasio", 1)]))
        self.assertEqual(text.splitlines()[0], "Se han creado 4 movimientos recurrentes.")
        self.assertIn("• Alquiler (×3)", text)
        self.assertIn("• Gimnasio", text)

    def test_long_lists_are_truncated(self):
        details = [(f"Regla {i}", 1) for i in range(MAX_DETAIL_LINES + 4)]
        _, text, _ = startup_message(empty(created=len(details), details=details))
        self.assertIn("y 4 más", text)
        self.assertNotIn(f"Regla {MAX_DETAIL_LINES + 1}", text)

    def test_skipped_repetitions_singular_and_plural(self):
        _, one, _ = startup_message(empty(skipped=1))
        _, many, _ = startup_message(empty(skipped=17))
        self.assertIn("Se ha omitido 1 repetición antigua", one)
        self.assertIn("Se han omitido 17 repeticiones antiguas", many)

    def test_errors_turn_it_into_a_warning(self):
        _, text, level = startup_message(empty(created=1, details=[("A", 1)], errors=["Regla 3: boom"]))
        self.assertEqual(level, "warning")
        self.assertIn("Regla 3: boom", text)

    def test_only_errors(self):
        title, text, level = startup_message(empty(errors=["x"]))
        self.assertEqual(level, "warning")
        self.assertNotIn("Se han creado", text)

    def test_many_errors_are_truncated(self):
        _, text, _ = startup_message(empty(errors=[f"e{i}" for i in range(7)]))
        self.assertIn("y 4 más", text)


class DetailsAndSafeWrapperTests(DatabaseTestCase):

    def _rule(self, **extra):
        data = dict(transaction_type="expense", category="Vivienda", description="Alquiler",
                    amount="600", frequency="monthly", start_date="2026-01-01",
                    today=D("2026-01-01"))
        data.update(extra)
        return rm.create_rule(**data)

    def test_details_list_each_rule_with_its_count(self):
        self._rule()
        self._rule(description="", category="Ocio", amount="30")        # sin descripción: usa la categoría
        rm.generate_due_transactions(D("2026-01-01"))
        summary = rm.generate_due_transactions(D("2026-03-05"))
        self.assertEqual(sorted(summary["details"]), [("Alquiler", 2), ("Ocio", 2)])
        self.assertEqual(summary["created"], 4)

    def test_nothing_created_means_no_details(self):
        self._rule()
        rm.generate_due_transactions(D("2026-01-01"))
        summary = rm.generate_due_transactions(D("2026-01-02"))
        self.assertEqual(summary["details"], [])
        self.assertIsNone(startup_message(summary))

    def test_safe_wrapper_matches_the_normal_result(self):
        self._rule()
        summary = rm.safe_generate_due_transactions(D("2026-01-01"))
        self.assertEqual(summary["created"], 1)
        self.assertEqual(summary["errors"], [])

    def test_safe_wrapper_never_raises_even_if_the_tables_are_missing(self):
        connection = db.connect()
        connection.execute("DROP TABLE recurring_rules"); connection.commit(); connection.close()
        summary = rm.safe_generate_due_transactions(D("2026-01-01"))
        self.assertEqual(summary["created"], 0)
        self.assertEqual(len(summary["errors"]), 1)
        _, text, level = startup_message(summary)
        self.assertEqual(level, "warning")
        self.assertIn("No se han podido generar", text)

    def test_the_whole_startup_flow_is_idempotent(self):
        """Abrir la aplicación varias veces el mismo día avisa solo la primera."""
        self._rule()
        first = startup_message(rm.safe_generate_due_transactions(D("2026-01-01")))
        second = startup_message(rm.safe_generate_due_transactions(D("2026-01-01")))
        third = startup_message(rm.safe_generate_due_transactions(D("2026-01-01")))
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertIsNone(third)
        self.assertEqual(len(db.get_transactions()), 1)


if __name__ == "__main__":
    unittest.main()