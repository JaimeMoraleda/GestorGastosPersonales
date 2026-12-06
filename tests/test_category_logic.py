import unittest

from ui import category_logic as cl


def category(category_id=1, name="Ocio", category_type="expense", active=True,
             color="#4C78C9", icon="", transactions=0, budgets=0):
    return {"id": category_id, "name": name, "type": category_type,
            "active": active, "color": color, "icon": icon,
            "transactions": transactions, "budgets": budgets}


class UsageTests(unittest.TestCase):

    def test_usage_text(self):
        self.assertEqual(cl.usage_text(0, 0), "Sin uso")
        self.assertEqual(cl.usage_text(1, 0), "1 movimiento")
        self.assertEqual(cl.usage_text(12, 0), "12 movimientos")
        self.assertEqual(cl.usage_text(0, 1), "1 presupuesto")
        self.assertEqual(cl.usage_text(2, 3), "2 movimientos · 3 presupuestos")

    def test_usage_sentence(self):
        self.assertEqual(cl.usage_sentence(0, 0), "")
        self.assertEqual(cl.usage_sentence(1, 1), "1 movimiento y 1 presupuesto")
        self.assertEqual(cl.usage_sentence(5, 0), "5 movimientos")


class ListTests(unittest.TestCase):

    def test_display_name(self):
        self.assertEqual(cl.display_name("Ocio"), "Ocio")
        self.assertEqual(cl.display_name("Ocio", ""), "Ocio")
        self.assertEqual(cl.display_name("Ocio", "  "), "Ocio")
        self.assertEqual(cl.display_name("Ocio", "🎬"), "🎬  Ocio")
        self.assertEqual(cl.display_name("Ocio", None), "Ocio")

    def test_visible_categories(self):
        items = [category(1), category(2, active=False)]
        self.assertEqual([c["id"] for c in cl.visible_categories(items, False)], [1])
        self.assertEqual([c["id"] for c in cl.visible_categories(items, True)], [1, 2])
        self.assertEqual(cl.visible_categories([], True), [])

    def test_counts_text(self):
        self.assertEqual(cl.counts_text([]), "0 categorías activas")
        self.assertEqual(cl.counts_text([category(1)]), "1 categoría activa")
        self.assertEqual(
            cl.counts_text([category(1), category(2), category(3, active=False)]),
            "2 categorías activas · 1 archivada")
        self.assertEqual(
            cl.counts_text([category(1, active=False), category(2, active=False)]),
            "0 categorías activas · 2 archivadas")

    def test_empty_message(self):
        title, message, button = cl.empty_message("expense", has_archived=False)
        self.assertIn("gastos", title)
        self.assertEqual(button, "Nueva categoría")
        title, message, button = cl.empty_message("income", has_archived=True)
        self.assertIn("ingresos", title)
        self.assertIn("archivadas", message)


class WarningTests(unittest.TestCase):

    def test_rename_warning_only_when_something_changes(self):
        self.assertIsNone(cl.rename_warning("Ocio", "Ocio", 5, 1))        # mismo nombre
        self.assertIsNone(cl.rename_warning("Ocio", "Tiempo libre", 0, 0))  # sin uso
        text = cl.rename_warning("Ocio", "Tiempo libre", 5, 1)
        self.assertIn("«Ocio»", text)
        self.assertIn("«Tiempo libre»", text)
        self.assertIn("5 movimientos y 1 presupuesto", text)

    def test_case_only_rename_still_warns_when_used(self):
        self.assertIsNotNone(cl.rename_warning("ocio", "Ocio", 1, 0))

    def test_messages_mention_the_name(self):
        self.assertIn("«Ocio»", cl.archive_message("Ocio"))
        self.assertIn("restaurarla", cl.archive_message("Ocio"))
        self.assertIn("«Ocio»", cl.delete_message("Ocio"))


class MergeTests(unittest.TestCase):

    def setUp(self):
        self.source = category(1, "Comida")
        self.items = [
            self.source,
            category(2, "Alimentación"),
            category(3, "Antigua", active=False),
            category(4, "Salario", category_type="income"),
        ]

    def test_targets_are_active_and_same_type_and_not_itself(self):
        self.assertEqual([c["id"] for c in cl.merge_targets(self.items, self.source)], [2])

    def test_no_targets(self):
        self.assertEqual(cl.merge_targets([self.source], self.source), [])

    def test_preview_without_choice(self):
        self.assertIn("Elige", cl.merge_preview("Comida", "", 3, 1))
        self.assertIn("Elige", cl.merge_preview("Comida", None, 3, 1))

    def test_preview_with_usage_and_budgets(self):
        text = cl.merge_preview("Comida", "Alimentación", 3, 1)
        self.assertIn("3 movimientos y 1 presupuesto", text)
        self.assertIn("se sumarán", text)
        self.assertIn("dejará de existir", text)

    def test_preview_without_budgets_does_not_mention_summing(self):
        text = cl.merge_preview("Comida", "Alimentación", 3, 0)
        self.assertNotIn("sumarán", text)

    def test_preview_of_an_unused_category(self):
        self.assertIn("no tiene movimientos ni presupuestos",
                      cl.merge_preview("Comida", "Alimentación", 0, 0))

    def test_summary(self):
        result = {"transactions": 4, "budgets_moved": 1, "budgets_summed": 2,
                  "target": "Alimentación"}
        text = cl.merge_summary("Comida", result)
        self.assertIn("«Comida» se ha fusionado en «Alimentación»", text)
        self.assertIn("Movimientos reasignados: 4", text)
        self.assertIn("Presupuestos movidos: 1", text)
        self.assertIn("sumados a los existentes: 2", text)

    def test_summary_omits_zero_lines(self):
        result = {"transactions": 0, "budgets_moved": 0, "budgets_summed": 0,
                  "target": "Alimentación"}
        self.assertEqual(cl.merge_summary("Comida", result).count("\n"), 0)


if __name__ == "__main__":
    unittest.main()