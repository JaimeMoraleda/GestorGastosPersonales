"""Gráficos de la comparación entre dos meses."""

from matplotlib.figure import Figure

from services.validators import month_label
from visualization import chart_style as style
from visualization.chart_data import has_activity, line_values, short_month


def build_comparison_figure(comparison, series):
    """Dos gráficos: gasto por categoría en los dos meses y evolución
    de los últimos meses (ingresos, gastos y ahorro)."""

    figure = Figure(figsize=(10, 7), dpi=100)
    style.style_figure(figure)

    grid = figure.add_gridspec(2, 1, hspace=0.6)
    figure.subplots_adjust(left=0.08, right=0.97, top=0.93, bottom=0.09)

    _categories(figure.add_subplot(grid[0]), comparison)
    _evolution(figure.add_subplot(grid[1]), series)

    return figure


def _categories(ax, comparison):

    categories = comparison["categories"][:8]

    if not categories:
        style.show_empty(ax, "Gasto por categoría", "No hay gastos en estos meses")
        return

    style.style_axes(ax, grid_axis="y")
    style.set_title(ax, "Gasto por categoría (primero los que más cambian)")

    positions = range(len(categories))
    width = 0.38

    ax.bar([p - width / 2 for p in positions], [c["a"] for c in categories],
           width, label=month_label(comparison["a"]["month"]),
           color=style.color("CHART_REFERENCE"))
    ax.bar([p + width / 2 for p in positions], [c["b"] for c in categories],
           width, label=month_label(comparison["b"]["month"]),
           color=style.color("PRIMARY"))

    ax.set_xticks(list(positions))
    ax.set_xticklabels([c["category"] for c in categories], rotation=20, ha="right")
    ax.set_ylabel("Importe (€)")

    style.place_legend_above(ax, ncol=2)


def _evolution(ax, series):

    if not has_activity(series):
        style.show_empty(ax, "Evolución mensual", "Todavía no hay movimientos")
        return

    style.style_axes(ax, grid_axis="y")
    style.set_title(ax, f"Evolución de los últimos {len(series)} meses")

    positions = list(range(len(series)))

    for key, label, name, dashed in (
        ("income", "Ingresos", "INCOME", False),
        ("expenses", "Gastos", "EXPENSE", False),
        ("savings", "Ahorro", "SAVINGS", True),
    ):
        ax.plot(positions, line_values(series, key), marker="o", markersize=5,
                linewidth=2, linestyle="--" if dashed else "-",
                color=style.color(name), label=label)

    ax.axhline(0, color=style.color("BORDER"), linewidth=1)
    ax.set_xticks(positions)
    ax.set_xticklabels([short_month(m["month"]) for m in series], rotation=45)
    ax.set_ylabel("Importe (€)")

    style.place_legend_above(ax, ncol=3)