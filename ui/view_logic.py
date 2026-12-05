"""Lógica de presentación de las vistas, sin Tkinter (se puede probar)."""

from services.validators import parse_month


def read_month(text):
    """Texto de un selector de mes -> 'AAAA-MM' normalizado, o None."""

    try:
        return parse_month(text)
    except ValueError:
        return None


# --------------------------------------------------------- vista de presupuestos

def remaining_card(total):
    """Tercera tarjeta de presupuestos: (título, importe, color del tema).

    `total` es el resumen global de get_budget_summary (None si no hay
    presupuestos).
    """

    if total is None:
        return "RESTANTE", 0.0, "SUCCESS"

    if total["excess"] > 0:
        return "EXCESO", total["excess"], "DANGER"

    return "RESTANTE", total["remaining"], "SUCCESS"


def summary_alert(summary):
    """Mensaje bajo las tarjetas: (texto, color del tema)."""

    if not summary["items"]:
        return "", "TEXT"

    exceeded = summary["exceeded"]

    if exceeded:
        names = ", ".join(item["category"] for item in exceeded)
        return f"⚠ Presupuestos excedidos: {names}", "DANGER"

    return "✔ Ningún presupuesto excedido este mes.", "SUCCESS"


def remaining_text(item):
    """Columna 'Restante / exceso' de la tabla de presupuestos."""

    if item["status"] == "exceeded":
        return f"-{item['excess']:.2f} €"

    return f"{item['remaining']:.2f} €"


# ------------------------------------------------------- vista de estadísticas

def _money(value):
    return f"{value:.2f} €"


def _signed(value):
    return f"{value:+.2f} €"


def _percent(value):
    return "—" if value is None else f"{value:+.1f}%"


def _delta_tags(diff, higher_is_better):
    """Verde si el cambio es bueno, rojo si es malo, sin color si no hay."""

    if diff == 0:
        return ()

    good = (diff > 0) == higher_is_better

    return ("good",) if good else ("bad",)


def comparison_rows(comparison, max_categories=6):
    """Filas de la tabla de comparación: lista de (valores, etiquetas)."""

    rows = []
    totals = comparison["totals"]

    # En los gastos subir es malo; en ingresos y ahorro es bueno
    for name, key, higher_is_better in (
        ("Ingresos", "income", True),
        ("Gastos", "expenses", False),
        ("Ahorro", "savings", True),
    ):
        data = totals[key]
        rows.append((
            (name, _money(data["a"]), _money(data["b"]),
             _signed(data["diff"]), _percent(data["pct"])),
            _delta_tags(data["diff"], higher_is_better) + ("total",),
        ))

    rate_a = comparison["a"]["savings_rate"]
    rate_b = comparison["b"]["savings_rate"]

    rows.append((
        ("Tasa de ahorro",
         "—" if rate_a is None else f"{rate_a:.1f}%",
         "—" if rate_b is None else f"{rate_b:.1f}%",
         "", ""),
        (),
    ))

    for item in comparison["categories"][:max_categories]:
        rows.append((
            (f"   Gasto en {item['category']}",
             _money(item["a"]), _money(item["b"]),
             _signed(item["diff"]), _percent(item["pct"])),
            _delta_tags(item["diff"], False),
        ))

    return rows