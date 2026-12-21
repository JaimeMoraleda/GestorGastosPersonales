import unittest
from datetime import date, timedelta

from database import db, recurring_db
from services import category_manager as cm
from services import recurring_manager as rm
from tests.base import DatabaseTestCase

D = date.fromisoformat


def rule(**overrides):
    data = dict(
        transaction_type="expense", category="Vivienda", description="Alquiler",
        amount="600", frequency="monthly", start_date="2026-01-01",
        end_date=None, today=D("2026-01-01"),
    )
    data.update(overrides)
    return rm.create_rule(**data)


def transactions(description=None):
    rows = db.get_transactions()
    return [r for r in rows if description is None or r[4] == description]


def dates(description=None):
    return sorted(r[1] for r in transactions(description))


class CreateRuleTests(DatabaseTestCase):

    def test_creates_a_rule_and_normalizes_the_data(self):
        rule_id = rule(amount="1.234,56", description="  Alquiler  ", category="vivienda")
        found = rm.find_rule(rule_id, today=D("2026-01-01"))
        self.assertEqual(found["amount"], 1234.56)
        self.assertEqual(found["description"], "Alquiler")
        self.assertEqual(found["frequency_label"], "Mensual")
        self.assertEqual(found["next_date"], "2026-01-01")
        self.assertTrue(found["active"])

    def test_category_is_created_and_uses_the_canonical_spelling(self):
        cm.ensure_category("Vivienda", "expense")      # puede existir ya (categorías por defecto)
        rule(category="VIVIENDA")
        self.assertEqual(rm.list_rules(D("2026-01-01"))[0]["category"], "Vivienda")
        rule(category="Gimnasio", description="Gym")
        names = [c["name"] for c in cm.list_categories("expense")]
        self.assertIn("Gimnasio", names)

    def test_accepts_spanish_labels(self):
        rule_id = rule(transaction_type="Ingreso", frequency="Semanal", category="Salario")
        found = rm.find_rule(rule_id, D("2026-01-01"))
        self.assertEqual((found["type"], found["frequency"]), ("income", "weekly"))

    def test_invalid_data_is_rejected_and_nothing_is_saved(self):
        bad = [
            dict(amount="0"), dict(amount="abc"), dict(amount="nan"), dict(amount=""),
            dict(frequency="daily"), dict(frequency=None),
            dict(start_date="2026-02-31"), dict(start_date=""),
            dict(end_date="2025-12-31"), dict(end_date="mañana"),
            dict(transaction_type="otro"), dict(category="  "), dict(description="x" * 201),
        ]
        for overrides in bad:
            with self.subTest(**overrides):
                with self.assertRaises(ValueError):
                    rule(**overrides)
        self.assertEqual(rm.list_rules(), [])

    def test_does_not_backfill_the_past(self):
        """Una regla creada hoy con inicio en junio NO rellena junio-noviembre."""
        rule(start_date="2026-06-15", today=D("2026-12-09"))
        summary = rm.generate_due_transactions(D("2026-12-09"))
        self.assertEqual(summary["created"], 0)
        self.assertEqual(transactions(), [])

    def test_the_first_future_date_is_generated_when_it_arrives(self):
        rule(start_date="2026-06-15", today=D("2026-12-09"))
        rm.generate_due_transactions(D("2026-12-14"))
        self.assertEqual(dates(), [])
        rm.generate_due_transactions(D("2026-12-15"))
        self.assertEqual(dates(), ["2026-12-15"])

    def test_a_rule_starting_today_is_generated_today(self):
        rule(start_date="2026-12-09", today=D("2026-12-09"))
        summary = rm.generate_due_transactions(D("2026-12-09"))
        self.assertEqual(summary["created"], 1)
        self.assertEqual(dates(), ["2026-12-09"])


class GenerationTests(DatabaseTestCase):

    def test_generated_transaction_has_the_rule_data(self):
        rule(amount="600", description="Alquiler", category="Vivienda")
        rm.generate_due_transactions(D("2026-01-01"))
        row = transactions("Alquiler")[0]
        self.assertEqual(row[1:], ("2026-01-01", "expense", "Vivienda", "Alquiler", 600.0))

    def test_running_it_many_times_never_duplicates(self):
        rule()
        for _ in range(5):
            rm.generate_due_transactions(D("2026-01-01"))
        self.assertEqual(len(transactions()), 1)

    def test_catch_up_after_the_app_was_closed(self):
        rule()                                                # 1 de enero
        rm.generate_due_transactions(D("2026-01-01"))
        summary = rm.generate_due_transactions(D("2026-04-10"))
        self.assertEqual(summary["created"], 3)
        self.assertEqual(dates(), ["2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01"])

    def test_two_rules_the_same_day_both_generate(self):
        rule(description="Alquiler")
        rule(description="Gimnasio", category="Ocio", amount="30")
        summary = rm.generate_due_transactions(D("2026-01-01"))
        self.assertEqual((summary["created"], summary["rules"]), (2, 2))

    def test_weekly_and_yearly(self):
        rule(description="Semanal", frequency="weekly", start_date="2026-01-05", today=D("2026-01-05"))
        rule(description="Anual", frequency="yearly", start_date="2026-01-05", today=D("2026-01-05"), category="Seguro")
        rm.generate_due_transactions(D("2026-03-02"))                 # 8 semanas después
        self.assertEqual(len(transactions("Semanal")), 9)
        self.assertEqual(dates("Semanal")[:2], ["2026-01-05", "2026-01-12"])
        rm.generate_due_transactions(D("2027-01-05"))
        self.assertEqual(dates("Anual"), ["2026-01-05", "2027-01-05"])

    def test_month_end_rule_returns_to_the_31st(self):
        rule(start_date="2026-01-31", today=D("2026-01-31"), description="Fin de mes")
        rm.generate_due_transactions(D("2026-05-31"))
        self.assertEqual(
            dates("Fin de mes"),
            ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"])

    def test_end_date_stops_generation(self):
        rule(end_date="2026-03-15")
        rm.generate_due_transactions(D("2026-12-01"))
        self.assertEqual(dates(), ["2026-01-01", "2026-02-01", "2026-03-01"])

    def test_catch_up_cap_keeps_the_latest_and_skips_the_rest_for_good(self):
        rule(frequency="weekly", start_date="2026-01-05", today=D("2026-01-05"))
        summary = rm.generate_due_transactions(D("2026-01-05") + timedelta(weeks=40))
        self.assertEqual(summary["created"], rm.MAX_CATCHUP)
        self.assertEqual(summary["skipped"], 41 - rm.MAX_CATCHUP)
        # lo omitido no vuelve nunca
        again = rm.generate_due_transactions(D("2026-01-05") + timedelta(weeks=40))
        self.assertEqual((again["created"], again["skipped"]), (0, 0))
        self.assertEqual(len(transactions()), rm.MAX_CATCHUP)
        self.assertEqual(max(dates()), (D("2026-01-05") + timedelta(weeks=40)).isoformat())

    def test_a_deleted_generated_transaction_is_not_regenerated(self):
        rule()
        rm.generate_due_transactions(D("2026-01-01"))
        connection = db.connect()
        connection.execute("DELETE FROM transactions"); connection.commit(); connection.close()
        rm.generate_due_transactions(D("2026-01-20"))
        self.assertEqual(transactions(), [])

    def test_editing_a_generated_transaction_does_not_regenerate_it(self):
        rule()
        rm.generate_due_transactions(D("2026-01-01"))
        connection = db.connect()
        connection.execute("UPDATE transactions SET date = '2026-01-20'"); connection.commit(); connection.close()
        rm.generate_due_transactions(D("2026-01-25"))
        self.assertEqual(len(transactions()), 1)

    def test_very_old_start_date_is_fast_and_correct(self):
        rule(frequency="weekly", start_date="1950-01-02", today=D("2026-12-01"))
        summary = rm.generate_due_transactions(D("2026-12-14"))
        self.assertLessEqual(summary["created"], 2)

    def test_inactive_and_missing_rules_are_ignored(self):
        rule_id = rule()
        rm.pause_rule(rule_id)
        self.assertEqual(rm.generate_due_transactions(D("2026-06-01"))["created"], 0)
        self.assertIsNone(recurring_db.generate(99999, "2026-01-01"))


class AtomicityTests(DatabaseTestCase):

    def test_a_failure_leaves_no_half_generated_state_and_it_recovers(self):
        rule()
        connection = db.connect()
        connection.execute(
            "CREATE TRIGGER boom BEFORE INSERT ON transactions "
            "BEGIN SELECT RAISE(ABORT, 'fallo simulado'); END")
        connection.commit(); connection.close()

        summary = rm.generate_due_transactions(D("2026-01-01"))
        self.assertEqual(summary["created"], 0)
        self.assertEqual(len(summary["errors"]), 1)
        self.assertEqual(transactions(), [])
        self.assertEqual(recurring_db.get_recorded_dates(1), set())   # nada quedó registrado

        connection = db.connect()
        connection.execute("DROP TRIGGER boom"); connection.commit(); connection.close()

        summary = rm.generate_due_transactions(D("2026-01-01"))
        self.assertEqual(summary["created"], 1)                       # se recupera sin duplicar
        self.assertEqual(len(transactions()), 1)

    def test_one_broken_rule_does_not_block_the_others(self):
        good = rule(description="Buena")
        connection = db.connect()
        connection.execute(
            "INSERT INTO recurring_rules (type,category,description,amount_cents,frequency,start_date) "
            "VALUES ('expense','X','Rota',100,'monthly','fecha-rota')")
        connection.commit(); connection.close()
        summary = rm.generate_due_transactions(D("2026-01-01"))
        self.assertEqual(summary["created"], 1)
        self.assertEqual(len(summary["errors"]), 1)
        self.assertEqual(len(transactions("Buena")), 1)


class EditPauseDeleteTests(DatabaseTestCase):

    def test_changing_the_amount_only_affects_future_dates(self):
        rule_id = rule(amount="600")
        rm.generate_due_transactions(D("2026-01-01"))
        rm.edit_rule(rule_id, "expense", "Vivienda", "Alquiler", "650", "monthly",
                     "2026-01-01", None, today=D("2026-01-15"))
        rm.generate_due_transactions(D("2026-02-01"))
        self.assertEqual([r[5] for r in sorted(transactions(), key=lambda r: r[1])], [600.0, 650.0])

    def test_changing_the_schedule_does_not_generate_the_past(self):
        rule_id = rule()
        rm.generate_due_transactions(D("2026-03-20"))
        self.assertEqual(len(transactions()), 3)                      # 1 ene, 1 feb, 1 mar
        rm.edit_rule(rule_id, "expense", "Vivienda", "Alquiler", "600", "monthly",
                     "2026-01-15", None, today=D("2026-03-20"))      # ahora el día 15
        summary = rm.generate_due_transactions(D("2026-03-20"))
        self.assertEqual(summary["created"], 0)
        self.assertEqual(rm.find_rule(rule_id, D("2026-03-20"))["next_date"], "2026-04-15")
        rm.generate_due_transactions(D("2026-04-15"))
        self.assertEqual(len(transactions()), 4)

    def test_moving_the_day_earlier_does_not_duplicate_the_month(self):
        rule_id = rule(start_date="2026-01-20", today=D("2026-01-20"))
        rm.generate_due_transactions(D("2026-12-21"))                 # generó hasta el 20 de dic
        count = len(transactions())
        rm.edit_rule(rule_id, "expense", "Vivienda", "Alquiler", "600", "monthly",
                     "2026-01-05", None, today=D("2026-12-21"))      # ahora el día 5
        rm.generate_due_transactions(D("2026-12-21"))
        self.assertEqual(len(transactions()), count)

    def test_edit_validates_and_rejects_unknown_rules(self):
        rule_id = rule()
        with self.assertRaises(ValueError):
            rm.edit_rule(rule_id, "expense", "Vivienda", "x", "0", "monthly", "2026-01-01")
        with self.assertRaises(ValueError):
            rm.edit_rule(999, "expense", "Vivienda", "x", "5", "monthly", "2026-01-01")
        self.assertEqual(rm.find_rule(rule_id)["amount"], 600.0)

    def test_pausing_stops_generation_and_resuming_does_not_backfill(self):
        rule_id = rule()
        rm.generate_due_transactions(D("2026-01-01"))
        rm.pause_rule(rule_id)
        rm.generate_due_transactions(D("2026-06-01"))
        self.assertEqual(len(transactions()), 1)
        rm.resume_rule(rule_id, today=D("2026-06-10"))
        rm.generate_due_transactions(D("2026-06-10"))
        self.assertEqual(len(transactions()), 1)                      # el hueco no se rellena
        rm.generate_due_transactions(D("2026-07-01"))
        self.assertEqual(dates()[-1], "2026-07-01")

    def test_paused_rule_has_no_next_date_and_is_not_upcoming(self):
        rule_id = rule()
        rm.pause_rule(rule_id)
        self.assertIsNone(rm.find_rule(rule_id, D("2026-01-01"))["next_date"])
        self.assertEqual(rm.get_upcoming(today=D("2026-01-01")), [])

    def test_deleting_a_rule_keeps_its_generated_transactions(self):
        rule_id = rule()
        rm.generate_due_transactions(D("2026-02-10"))
        rm.delete_rule(rule_id)
        self.assertEqual(len(transactions()), 2)
        self.assertEqual(rm.list_rules(), [])
        self.assertEqual(recurring_db.get_recorded_dates(rule_id), set())
        with self.assertRaises(ValueError):
            rm.delete_rule(rule_id)

    def test_bad_ids(self):
        for bad in (0, -1, "x", None, 12345):
            with self.subTest(id=bad):
                with self.assertRaises(ValueError):
                    rm.pause_rule(bad)


class UpcomingTests(DatabaseTestCase):

    def test_next_30_days_sorted_and_excluding_today(self):
        rule(description="Alquiler", start_date="2026-01-01")
        rule(description="Gimnasio", category="Ocio", amount="30", start_date="2026-01-10", today=D("2026-01-10"))
        rm.generate_due_transactions(D("2026-12-09"))
        upcoming = rm.get_upcoming(today=D("2026-12-09"))
        self.assertEqual([(u["date"], u["description"]) for u in upcoming],
                         [("2026-12-10", "Gimnasio"), ("2027-01-01", "Alquiler")])
        self.assertTrue(all(u["date"] > "2026-12-09" for u in upcoming))

    def test_window_length_and_weekly_repetitions(self):
        rule(frequency="weekly", start_date="2026-12-01", today=D("2026-12-01"), description="Semanal")
        week = rm.get_upcoming(days=7, today=D("2026-12-09"))
        self.assertEqual([u["date"] for u in week], ["2026-12-15"])
        month = rm.get_upcoming(days=30, today=D("2026-12-09"))
        self.assertEqual(len(month), 4)

    def test_end_date_is_respected(self):
        rule(end_date="2026-12-20", start_date="2026-12-01", today=D("2026-12-01"), frequency="weekly")
        dates_ = [u["date"] for u in rm.get_upcoming(today=D("2026-12-09"))]
        self.assertEqual(dates_, ["2026-12-15"])

    def test_amounts_and_labels_are_ready_for_the_screen(self):
        rule(amount="49.99", description="Seguro", category="Seguros", frequency="yearly",
             start_date="2026-12-20", today=D("2026-12-01"))
        item = rm.get_upcoming(today=D("2026-12-09"))[0]
        self.assertEqual((item["amount"], item["frequency_label"], item["category"]),
                         (49.99, "Anual", "Seguros"))


if __name__ == "__main__":
    unittest.main()