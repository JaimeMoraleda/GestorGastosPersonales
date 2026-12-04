
import tkinter as tk
from tkinter import messagebox

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from services.statistics import get_overview_data
from theme import colors, typography


def show_charts_window(parent):

    data = get_overview_data()

    if not data["has_data"]:
        messagebox.showinfo(
            "Sin datos",
            "Todavía no hay movimientos registrados.",
            parent=parent
        )
        return

    # Datos de gastos por categoría
    categories = [item[0] for item in data["expenses_by_category"]]
    amounts = [item[1] for item in data["expenses_by_category"]]

    total_income = data["income"]
    total_expenses = data["expenses"]

    # Crear ventana de gráficos
    window = tk.Toplevel(parent)
    window.title("Análisis financiero")
    window.geometry("1100x750")
    window.minsize(850, 600)
    window.configure(bg=colors.BACKGROUND)

    tk.Label(
        window,
        text="Análisis financiero",
        font=typography.TITLE_WINDOW,
        fg=colors.TEXT_TITLE,
        bg=colors.BACKGROUND
    ).pack(anchor="w", padx=25, pady=(20, 10))

    # Crear figura de Matplotlib
    figure = Figure(figsize=(11, 7), dpi=100)
    figure.subplots_adjust(
        left=0.08,
        right=0.96,
        top=0.91,
        bottom=0.10,
        hspace=0.35,
        wspace=0.30
    )

    grid = figure.add_gridspec(2, 2)

    # Gráfico 1: gastos por categoría
    ax1 = figure.add_subplot(grid[0, 0])

    if categories:

        ax1.bar(categories, amounts)

        ax1.set_title("Gastos por categoría", fontweight="bold")
        ax1.set_xlabel("Categoría")
        ax1.set_ylabel("Importe (€)")
        ax1.tick_params(axis="x", rotation=25)

    else:
        ax1.text(
            0.5, 0.5,
            "Todavía no hay gastos registrados",
            ha="center",
            va="center"
        )
        ax1.set_title("Gastos por categoría", fontweight="bold")
        ax1.set_xticks([])
        ax1.set_yticks([])

    # Gráfico 2: distribución de gastos
    ax2 = figure.add_subplot(grid[0, 1])

    if categories and sum(amounts) > 0:

        ax2.pie(
            amounts,
            labels=categories,
            autopct="%1.1f%%",
            startangle=90
        )

        ax2.set_title("Distribución de gastos", fontweight="bold")

    else:
        ax2.text(
            0.5, 0.5,
            "No hay gastos para representar",
            ha="center",
            va="center"
        )
        ax2.set_title("Distribución de gastos", fontweight="bold")
        ax2.set_xticks([])
        ax2.set_yticks([])

    # Gráfico 3: comparación entre ingresos y gastos
    ax3 = figure.add_subplot(grid[1, :])

    labels = ["Ingresos", "Gastos"]
    values = [total_income, total_expenses]

    ax3.bar(labels, values)

    ax3.set_title("Comparación entre ingresos y gastos", fontweight="bold")
    ax3.set_ylabel("Importe (€)")

    # Integrar Matplotlib dentro de Tkinter
    canvas = FigureCanvasTkAgg(figure, master=window)
    canvas.draw()

    canvas.get_tk_widget().pack(
        fill="both",
        expand=True,
        padx=15,
        pady=(0, 15)
    )
