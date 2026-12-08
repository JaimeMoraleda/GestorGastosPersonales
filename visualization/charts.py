
"""Gráficos de la pantalla «Gráficos»: visión general de gastos."""

from matplotlib.figure import Figure

from theme import theme_manager
from theme.category_colors import category_color
from visualization import chart_style as style
from visualization.chart_data import (
    group_categories,
    has_activity,
    short_month,
    with_percentages,
)


# Categorías que se dibujan por separado; el resto se agrupa en «Resto».
MAX_GROUPS = 7


def _group_colors(groups, has_other, category_colors):
    """
    Obtiene un color para cada grupo de categorías.

    Las categorías normales utilizan su color guardado, si existe,
    ajustándolo al contraste del tema activo.

    Cuando se ha agrupado el resto de categorías, el último grupo
    recibe un color neutro para diferenciarlo de las categorías reales.
    """

    category_colors = category_colors or {}
    colors = []

    for index, (name, _) in enumerate(groups):

        # El último grupo es el agregado «Resto».
        # Una categoría real llamada «Resto» no entra aquí si no hay agregado.
        if has_other and index == len(groups) - 1:
            colors.append(theme_manager.get_color("CHART_REFERENCE"))
            continue

        normalized_name = str(name).strip().casefold()
        stored_color = category_colors.get(normalized_name)

        colors.append(category_color(name, stored_color))

    return colors


def build_overview_figure(data, series, category_colors=None):
    """Figura con el reparto de gastos, el ranking por categoría y la
    evolución mensual.

    `data` viene de services.statistics.get_overview_data y `series` de
    get_monthly_series. `category_colors` es {nombre en minúsculas: color
    guardado} (services.category_colors); sin él, cada categoría recibe un
    color estable de la paleta.
    """

    figure = Figure(figsize=(11, 7.4), dpi=100)
    style.style_figure(figure)
    figure.subplots_adjust(left=0.07, right=0.97, top=0.94, bottom=0.08)

    grid = figure.add_gridspec(
        2, 2,
        height_ratios=[1.1, 1],
        hspace=0.5,
        wspace=0.28,
    )

    items = data["expenses_by_category"]
    groups = group_categories(
        items,
        max_items=MAX_GROUPS,
        other_label="Resto",
    )

    total = sum(amount for _, amount in groups)

    colors = _group_colors(
        groups,
        len(items) > MAX_GROUPS,
        category_colors or {},
    )

    _donut(figure.add_subplot(grid[0, 0]), groups, total, colors)
    _ranking(figure.add_subplot(grid[0, 1]), groups, colors)
    _monthly(figure.add_subplot(grid[1, :]), series)

    return figure


def _donut(ax, groups, total, colors):

    if not groups or total <= 0:
        style.show_empty(
            ax,
            "Reparto de gastos",
            "Todavía no hay gastos registrados",
        )
        return

    ax.set_facecolor(style.color("SURFACE"))

    ax.pie(
        [amount for _, amount in groups],
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops={
            "width": 0.38,
            "edgecolor": style.color("SURFACE"),
            "linewidth": 2,
        },
    )

    ax.set_aspect("equal")
    style.set_title(ax, "Reparto de gastos")

    ax.text(
        0,
        0.07,
        f"{total:,.0f} €".replace(",", " "),
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color=style.color("TEXT_TITLE"),
    )

    ax.text(
        0,
        -0.17,
        "gastado en total",
        ha="center",
        va="center",
        fontsize=9,
        color=style.color("TEXT_MUTED"),
    )


def _ranking(ax, groups, colors):

    if not groups:
        style.show_empty(
            ax,
            "Gasto por categoría",
            "Todavía no hay gastos registrados",
        )
        return

    items = with_percentages(groups)

    # La categoría con mayor gasto aparece arriba.
    names = [name for name, _, _ in reversed(items)]
    amounts = [amount for _, amount, _ in reversed(items)]
    shares = [share for _, _, share in reversed(items)]
    bar_colors = list(reversed(colors))

    style.style_axes(ax, grid_axis="x")
    style.set_title(ax, "Gasto por categoría")

    bars = ax.barh(
        names,
        amounts,
        color=bar_colors,
        height=0.62,
    )

    largest = max(amounts)

    ax.set_xlim(0, largest * 1.32)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(
        axis="y",
        colors=style.color("TEXT"),
        labelsize=10,
    )
    ax.grid(False)

    for bar, amount, share in zip(bars, amounts, shares):
        ax.text(
            bar.get_width() + largest * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{amount:,.2f} €  ·  {share:.0f}%".replace(",", " "),
            va="center",
            fontsize=9,
            color=style.color("TEXT_MUTED"),
        )


def _monthly(ax, series):

    if not has_activity(series):
        style.show_empty(
            ax,
            "Ingresos y gastos por mes",
            "Todavía no hay movimientos",
        )
        return

    style.style_axes(ax, grid_axis="y")
    style.set_title(
        ax,
        f"Ingresos y gastos de los últimos {len(series)} meses",
    )

    positions = range(len(series))
    width = 0.38

    ax.bar(
        [p - width / 2 for p in positions],
        [m["income"] for m in series],
        width,
        label="Ingresos",
        color=style.color("INCOME"),
    )

    ax.bar(
        [p + width / 2 for p in positions],
        [m["expenses"] for m in series],
        width,
        label="Gastos",
        color=style.color("EXPENSE"),
    )

    ax.set_xticks(list(positions))
    ax.set_xticklabels([
        short_month(m["month"])
        for m in series
    ])

    ax.set_ylabel("Importe (€)")

    style.place_legend_above(ax, ncol=2)
