"""Constantes compartidas por toda la aplicación."""

INCOME = "income"
EXPENSE = "expense"

DEFAULT_INCOME_CATEGORIES = [
    "Salario", "Beca", "Regalo", "Inversiones", "Otros"
]

DEFAULT_EXPENSE_CATEGORIES = [
    "Alimentación", "Transporte", "Vivienda", "Ocio",
    "Salud", "Educación", "Suscripciones", "Otros"
]

# Límites de validación
MAX_AMOUNT = 1_000_000_000
MAX_CATEGORY_LENGTH = 50
MAX_DESCRIPTION_LENGTH = 200
MIN_YEAR = 1900
MAX_YEAR = 2100

# Un presupuesto pasa a "aviso" cuando se consume este porcentaje
BUDGET_WARNING_PERCENT = 80
