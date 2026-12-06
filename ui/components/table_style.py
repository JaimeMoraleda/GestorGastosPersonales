"""Estilo de las tablas (ttk.Treeview) según el tema activo."""

from tkinter import ttk

from theme import theme_manager, typography


def apply_table_style():
    """Aplica al estilo global de Treeview los colores del modo activo."""

    color = theme_manager.get_color

    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Treeview",
        background=color("SURFACE"),
        fieldbackground=color("SURFACE"),
        foreground=color("TEXT"),
        rowheight=35,
        borderwidth=0,
        font=typography.LABEL,
    )

    style.configure(
        "Treeview.Heading",
        background=color("PROGRESS_TRACK"),
        foreground=color("TEXT"),
        font=typography.LABEL_BOLD,
        padding=10,
    )

    style.map(
        "Treeview",
        background=[("selected", color("SELECTION"))],
        foreground=[("selected", color("TEXT_TITLE"))],
    )

    
    style.configure(
        "Vertical.TScrollbar",
        background=color("BORDER"),
        troughcolor=color("SURFACE"),
        bordercolor=color("SURFACE"),
        lightcolor=color("BORDER"),
        darkcolor=color("BORDER"),
        arrowcolor=color("TEXT_MUTED"),
    )

def configure_status_tags(tree):
    """Etiquetas de color para el estado de un presupuesto."""

    color = theme_manager.get_color

    tree.tag_configure("ok", foreground=color("SUCCESS"))
    tree.tag_configure("warning", foreground=color("WARNING"))
    tree.tag_configure("exceeded", foreground=color("DANGER"))


def configure_delta_tags(tree):
    """Etiquetas de una tabla de comparación (cambio bueno, malo, total)."""

    color = theme_manager.get_color

    tree.tag_configure("good", foreground=color("SUCCESS"))
    tree.tag_configure("bad", foreground=color("DANGER"))
    tree.tag_configure("total", font=typography.LABEL_BOLD)


def configure_transaction_tags(tree):
    """Los ingresos se muestran en verde; los gastos con el color normal."""

    color = theme_manager.get_color

    tree.tag_configure("income", foreground=color("SUCCESS"))
    tree.tag_configure("expense", foreground=color("TEXT"))