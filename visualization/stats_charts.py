"""Figuras de matplotlib para las estadísticas (independientes de Tkinter)."""

from matplotlib.figure import Figure

from services.validators import month_label
from theme import colors

COLOR_INCOME = colors.SUCCESS
COLOR_EXPENSE = colors.DANGER
COLOR_SAVINGS = colors.PRIMARY
COLOR_REFERENCE = colors.CHART_REFERENCE


def _empty(ax, title, message):
    ax.set_title(title, fontweight="bold")
    ax.text(0.5, 0.5, message, ha="center", va="center", transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])


def build_comparison_figure(comparison, series):
    """Dos gráficos: categorías mes A vs mes B y evolución de los últimos meses."""

    figure = Figure(figsize=(10, 7), dpi=100)
    grid = figure.add_gridspec(2, 1, hspace=0.55)
    figure.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.09)

    a_label = month_label(comparison["a"]["month"])
    b_label = month_label(comparison["b"]["month"])

    # --- Gastos por categoría en los dos meses
    ax1 = figure.add_subplot(grid[0])
    categories = comparison["categories"][:8]

    if categories:
        positions = range(len(categories))
        width = 0.38

        ax1.bar([p - width / 2 for p in positions],
                [c["a"] for c in categories],
                width, label=a_label, color=COLOR_REFERENCE)
        ax1.bar([p + width / 2 for p in positions],
                [c["b"] for c in categories],
                width, label=b_label, color=COLOR_SAVINGS)

        ax1.set_xticks(list(positions))
        ax1.set_xticklabels([c["category"] for c in categories],
                            rotation=20, ha="right")
        ax1.set_ylabel("Importe (€)")
        ax1.set_title("Gastos por categoría", fontweight="bold")
        ax1.legend()
    else:
        _empty(ax1, "Gastos por categoría", "No hay gastos en estos meses")

    # --- Evolución mensual
    ax2 = figure.add_subplot(grid[1])

    if any(m["income"] or m["expenses"] for m in series):
        labels = [m["month"][2:] for m in series]
        ax2.plot(labels, [m["income"] for m in series],
                 marker="o", color=COLOR_INCOME, label="Ingresos")
        ax2.plot(labels, [m["expenses"] for m in series],
                 marker="o", color=COLOR_EXPENSE, label="Gastos")
        ax2.plot(labels, [m["savings"] for m in series],
                 marker="o", linestyle="--", color=COLOR_SAVINGS, label="Ahorro")
        ax2.axhline(0, color=colors.GRID_LINE, linewidth=0.8)
        ax2.set_ylabel("Importe (€)")
        ax2.set_title(f"Evolución de los últimos {len(series)} meses",
                      fontweight="bold")
        ax2.tick_params(axis="x", rotation=45)
        ax2.legend()
    else:
        _empty(ax2, "Evolución mensual", "Todavía no hay movimientos")

    return figure
