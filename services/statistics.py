"""Estadísticas financieras y comparación entre meses."""

from database.db import (
    get_expenses_by_category,
    get_expenses_by_category_and_month,
    get_monthly_totals,
    get_transactions,
)
from utils.money_utils import from_cents, to_cents
from services.validators import (
    current_month,
    month_label,
    parse_month,
    shift_month,
)


def _pct_change(old, new):
    """Variación porcentual; None si no hay base de comparación."""

    if old == 0:
        return None

    return round((new - old) / old * 100, 1)


def get_monthly_summary(month):
    """Ingresos, gastos, ahorro y gastos por categoría de un mes."""

    month = parse_month(month)

    income = 0.0
    expenses = 0.0

    for row_month, transaction_type, total in get_monthly_totals():
        if row_month == month:
            if transaction_type == "income":
                income += float(total)
            elif transaction_type == "expense":
                expenses += float(total)

    income = round(income, 2)
    expenses = round(expenses, 2)
    savings = round(income - expenses, 2)

    categories = {}

    for category, total in get_expenses_by_category_and_month(month):
        key = category.casefold()
        name, previous = categories.get(key, (category, 0.0))
        categories[key] = (name, previous + float(total))

    by_category = sorted(
        ((name, round(total, 2)) for name, total in categories.values()),
        key=lambda item: -item[1]
    )

    return {
        "month": month,
        "income": income,
        "expenses": expenses,
        "savings": savings,
        "savings_rate": round(savings / income * 100, 1) if income > 0 else None,
        "by_category": by_category,
        "has_data": income > 0 or expenses > 0,
    }


def compare_months(month_a, month_b):
    """Compara dos meses. `a` es el mes de referencia y `b` el actual.

    Las variaciones se calculan como b - a.
    """

    a = get_monthly_summary(month_a)
    b = get_monthly_summary(month_b)

    totals = {}

    for field in ("income", "expenses", "savings"):
        totals[field] = {
            "a": a[field],
            "b": b[field],
            "diff": round(b[field] - a[field], 2),
            "pct": _pct_change(a[field], b[field]),
        }

    names = {}
    values_a = {}
    values_b = {}

    for name, total in a["by_category"]:
        names.setdefault(name.casefold(), name)
        values_a[name.casefold()] = total

    for name, total in b["by_category"]:
        names.setdefault(name.casefold(), name)
        values_b[name.casefold()] = total

    categories = []

    for key, name in names.items():
        old = values_a.get(key, 0.0)
        new = values_b.get(key, 0.0)

        categories.append({
            "category": name,
            "a": old,
            "b": new,
            "diff": round(new - old, 2),
            "pct": _pct_change(old, new),
        })

    categories.sort(key=lambda item: -abs(item["diff"]))

    return {
        "a": a,
        "b": b,
        "totals": totals,
        "categories": categories,
        "insights": build_insights(a, b, totals, categories),
    }


def build_insights(a, b, totals, categories):
    """Frases sencillas que resumen la comparación."""

    insights = []

    if not a["has_data"] and not b["has_data"]:
        return ["No hay movimientos en ninguno de los dos meses."]

    if not a["has_data"]:
        return [f"No hay movimientos en {month_label(a['month'])} para comparar."]

    if not b["has_data"]:
        return [f"No hay movimientos en {month_label(b['month'])} para comparar."]

    spending = totals["expenses"]

    if spending["diff"] > 0:
        text = f"Has gastado {spending['diff']:.2f} € más"
    elif spending["diff"] < 0:
        text = f"Has gastado {-spending['diff']:.2f} € menos"
    else:
        text = "Has gastado lo mismo"

    if spending["pct"] is not None and spending["diff"] != 0:
        text += f" ({abs(spending['pct']):.1f}%)"

    insights.append(
        f"{text} en {month_label(b['month'])} que en {month_label(a['month'])}."
    )

    if categories:
        biggest = categories[0]

        if biggest["diff"] > 0:
            insights.append(
                f"El mayor aumento está en {biggest['category']}: "
                f"+{biggest['diff']:.2f} €."
            )
        elif biggest["diff"] < 0:
            insights.append(
                f"La mayor bajada está en {biggest['category']}: "
                f"{biggest['diff']:.2f} €."
            )

    savings = totals["savings"]

    if savings["diff"] > 0:
        insights.append(f"Tu ahorro ha mejorado en {savings['diff']:.2f} €.")
    elif savings["diff"] < 0:
        insights.append(f"Tu ahorro ha empeorado en {-savings['diff']:.2f} €.")

    return insights


def get_monthly_series(end_month=None, months=12):
    """Ingresos, gastos y ahorro de los últimos `months` meses
    (incluidos los meses sin movimientos, con ceros)."""

    end_month = parse_month(end_month) if end_month else current_month()

    if months < 1:
        raise ValueError("El número de meses debe ser al menos 1.")

    totals = {}

    for row_month, transaction_type, total in get_monthly_totals():
        totals.setdefault(row_month, {"income": 0.0, "expense": 0.0})
        totals[row_month][transaction_type] += float(total)

    series = []

    for offset in range(months - 1, -1, -1):
        month = shift_month(end_month, -offset)
        data = totals.get(month, {"income": 0.0, "expense": 0.0})

        series.append({
            "month": month,
            "income": round(data["income"], 2),
            "expenses": round(data["expense"], 2),
            "savings": round(data["income"] - data["expense"], 2),
        })

    return series


def get_available_months():
    """Meses con movimientos (más el actual), del más reciente al más antiguo."""

    months = {row[0] for row in get_monthly_totals() if row[0]}
    months.add(current_month())

    return sorted(months, reverse=True)



def summarize_transactions(transactions):
    """Totales de una lista de movimientos (filas de la base de datos).

    Suma en céntimos enteros, así que el resultado es exacto.
    """

    income_cents = 0
    expense_cents = 0

    for transaction in transactions:
        cents = to_cents(transaction[5])

        if transaction[2] == "income":
            income_cents += cents
        else:
            expense_cents += cents

    return {
        "income": from_cents(income_cents),
        "expenses": from_cents(expense_cents),
        "balance": from_cents(income_cents - expense_cents),
    }


def get_overview_data():
    """Datos globales para la ventana de gráficos."""

    transactions = get_transactions()
    totals = summarize_transactions(transactions)

    return {
        "has_data": bool(transactions),
        "expenses_by_category": [
            (category, float(total))
            for category, total in get_expenses_by_category()
        ],
        "income": totals["income"],
        "expenses": totals["expenses"],
    }