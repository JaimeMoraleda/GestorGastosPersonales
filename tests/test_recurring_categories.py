import unittest
from datetime import date

from database import category_db, db
from services import category_manager as cm
from services import recurring_manager as rm
from tests.base import DatabaseTestCase

D = date.fromisoformat


def new_rule(category="Vivienda", kind="expense"):
    return rm.create_rule(kind, category, "Regla", "100", "monthly",
                          "2026-01-01", today=D("2026-01-01"))


def rule_category(rule_id):
    return rm.find_rule(rule_id, D("2026-01-01"))["category"]


def category_id(name, kind="expense"):
    """ID de la categoría (la crea si no existe): vale con o sin categorías
    precargadas en la base de datos de pruebas."""
    return cm.ensure_category(name, kind)


def insert_transaction(kind, category, description="legacy"):
    connection = db.connect()
    connection.execute(
        "INSERT INTO transactions (date,type,category,description,amount_cents) "
        "VALUES ('2026-12-03',?,?,?,100)", (kind, category, description))
    connection.commit(); connection.close()


class RecurringFollowsCategoryTests(DatabaseTestCase):

    def test_renaming_a_category_updates_its_rules(self):
        rule_id = new_rule("Vivienda")
        cm.edit_category(category_id("Vivienda"), "Hogar Prueba", "#4C78C9")
        self.assertEqual(rule_category(rule_id), "Hogar Prueba")

    def test_renaming_does_not_touch_rules_of_the_other_type(self):
        expense = new_rule("Mixta", "expense")
        income = new_rule("Mixta", "income")
        cm.edit_category(category_id("Mixta", "expense"), "Mixta 2", "#4C78C9")
        self.assertEqual(rule_category(expense), "Mixta 2")
        self.assertEqual(rule_category(income), "Mixta")

    def test_merging_moves_the_rules_and_reports_it(self):
        rule_id = new_rule("Gimnasio")
        result = cm.merge_categories(category_id("Gimnasio"), category_id("Ocio"))
        self.assertEqual(rule_category(rule_id), "Ocio")
        # el resultado de la fusión conserva exactamente las mismas claves de siempre
        self.assertEqual(set(result), {"transactions", "budgets_moved", "budgets_summed", "target"})

    def test_a_merged_rule_generates_into_the_target_category(self):
        new_rule("Gimnasio")
        cm.merge_categories(category_id("Gimnasio"), category_id("Ocio"))
        rm.generate_due_transactions(D("2026-01-01"))
        self.assertEqual(db.get_transactions()[0][3], "Ocio")

    def test_a_category_used_only_by_a_rule_cannot_be_deleted(self):
        new_rule("Suscripción X")
        with self.assertRaises(ValueError) as caught:
            cm.delete_category(category_id("Suscripción X"))
        self.assertIn("recurrente", str(caught.exception))

    def test_after_deleting_the_rule_the_category_can_be_deleted(self):
        rule_id = new_rule("Suscripción Y")
        rm.delete_rule(rule_id)
        cm.delete_category(category_id("Suscripción Y"))
        self.assertNotIn("Suscripción Y", [c["name"] for c in cm.list_categories("expense")])

    def test_count_recurring(self):
        new_rule("Contado"); new_rule("Contado")
        self.assertEqual(category_db.count_recurring("expense", "contado"), 2)
        self.assertEqual(category_db.count_recurring("income", "Contado"), 0)


class CaseInsensitiveUnicodeTests(DatabaseTestCase):
    """Antes se usaba COLLATE NOCASE de SQLite, que solo entiende ASCII."""

    def test_usage_sees_accented_uppercase_variants(self):
        category_id("Educación")
        insert_transaction("expense", "EDUCACIÓN")
        self.assertEqual(category_db.count_usage("expense", "Educación"), (1, 0))

    def test_a_category_with_an_accented_variant_cannot_be_deleted(self):
        edu = category_id("Educación")
        insert_transaction("expense", "EDUCACIÓN")
        with self.assertRaises(ValueError):
            cm.delete_category(edu)

    def test_renaming_updates_accented_variants(self):
        edu = category_id("Educación")
        insert_transaction("expense", "EDUCACIÓN")
        db.add_budget("EDUCACIÓN", "2026-12", 50)
        cm.edit_category(edu, "Formación Prueba", "#4C78C9")
        self.assertEqual({r[3] for r in db.get_transactions()}, {"Formación Prueba"})
        self.assertEqual({r[1] for r in db.get_budgets()}, {"Formación Prueba"})

    def test_merging_moves_accented_variants_and_sums_budgets(self):
        source = category_id("Niño")
        target = category_id("Hijos")
        insert_transaction("expense", "NIÑO")
        db.add_budget("NIÑO", "2026-12", 30)
        db.add_budget("Hijos", "2026-12", 70)
        result = cm.merge_categories(source, target)
        self.assertEqual(result["transactions"], 1)
        self.assertEqual(result["budgets_summed"], 1)
        self.assertEqual([r[3] for r in db.get_transactions()], ["Hijos"])
        self.assertEqual([r[3] for r in db.get_budgets()], [100.0])

    def test_existing_ascii_behaviour_is_unchanged(self):
        ocio = category_id("Ocio")
        insert_transaction("expense", "ocio")
        self.assertEqual(category_db.count_usage("expense", "OCIO"), (1, 0))
        cm.edit_category(ocio, "Diversión Prueba", "#4C78C9")
        self.assertEqual([r[3] for r in db.get_transactions()], ["Diversión Prueba"])

    def test_a_failure_in_the_middle_of_a_merge_changes_nothing(self):
        source = category_id("Origen")
        target = category_id("Destino")
        new_rule("Origen")
        insert_transaction("expense", "Origen", "orig")
        connection = db.connect()
        connection.execute("CREATE TRIGGER boom BEFORE DELETE ON categories "
                           "BEGIN SELECT RAISE(ABORT, 'fallo simulado'); END")
        connection.commit(); connection.close()
        with self.assertRaises(Exception):
            cm.merge_categories(source, target)
        self.assertEqual([r[3] for r in db.get_transactions() if r[4] == "orig"], ["Origen"])
        self.assertEqual(rule_category(1), "Origen")


if __name__ == "__main__":
    unittest.main()