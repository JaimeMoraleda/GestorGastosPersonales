"""Estilo común de los gráficos: colores del tema activo (claro u oscuro)."""

import matplotlib

from theme import theme_manager, typography

# La fuente de la aplicación; si no existe, matplotlib usa la siguiente
matplotlib.rcParams["font.sans-serif"] = [typography.FONT_FAMILY, "DejaVu Sans"]
matplotlib.rcParams["font.family"] = "sans-serif"


def color(name):
    return theme_manager.get_color(name)


def style_figure(figure):
    figure.set_facecolor(color("SURFACE"))


def style_axes(ax, grid_axis="y"):
    """Ejes limpios: sin marco superior/derecho y con rejilla suave."""

    ax.set_facecolor(color("SURFACE"))

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    for side in ("left", "bottom"):
        ax.spines[side].set_color(color("BORDER"))

    ax.tick_params(colors=color("TEXT_MUTED"), labelsize=9, length=0)
    ax.xaxis.label.set_color(color("TEXT_MUTED"))
    ax.yaxis.label.set_color(color("TEXT_MUTED"))

    if grid_axis:
        ax.grid(axis=grid_axis, color=color("GRID_LINE"), linewidth=0.7, alpha=0.7)
        ax.set_axisbelow(True)


def set_title(ax, text):
    ax.set_title(
        text, loc="left", fontsize=12, fontweight="bold",
        color=color("TEXT_TITLE"), pad=14,
    )


def style_legend(legend):
    legend.get_frame().set_visible(False)

    for text in legend.get_texts():
        text.set_color(color("TEXT"))


def place_legend_above(ax, **kwargs):
    """Leyenda encima del gráfico, a la derecha: no tapa ningún dato."""

    legend = ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), **kwargs)
    style_legend(legend)

    return legend


def show_empty(ax, title, message):
    """Eje vacío con un mensaje (cuando no hay datos que dibujar)."""

    style_axes(ax, grid_axis=None)
    set_title(ax, title)
    ax.set_xticks([])
    ax.set_yticks([])

    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)

    ax.text(
        0.5, 0.5, message, ha="center", va="center",
        transform=ax.transAxes, color=color("TEXT_MUTED"), fontsize=10,
    )