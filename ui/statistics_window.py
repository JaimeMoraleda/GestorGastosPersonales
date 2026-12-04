"""Ventana de estadísticas y comparación entre meses."""

import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from services.statistics import (
    compare_months,
    get_available_months,
    get_monthly_series,
)
from services.validators import (
    current_month,
    month_label,
    parse_month,
    shift_month,
)
from visualization.stats_charts import build_comparison_figure
from theme import colors, typography

BG = colors.BACKGROUND
GOOD = colors.SUCCESS
BAD = colors.DANGER


def _money(value):
    return f"{value:.2f} €"


def _signed(value):
    return f"{value:+.2f} €"


def _percent(value):
    return "—" if value is None else f"{value:+.1f}%"


class StatisticsWindow:

    def __init__(self, parent):

        self.window = tk.Toplevel(parent)
        self.window.title("Estadísticas y comparación mensual")
        self.window.geometry("1100x820")
        self.window.minsize(900, 650)
        self.window.configure(bg=BG)

        self.canvas = None

        months = get_available_months()
        current = current_month()
        previous = shift_month(current, -1)

        self.month_a = tk.StringVar(value=previous)
        self.month_b = tk.StringVar(value=current)

        self._build_header(months)
        self._build_summary()
        self._build_chart_area()

        self.refresh()

    def _build_header(self, months):

        tk.Label(
            self.window, text="Comparación entre meses",
            font=typography.TITLE_WINDOW, fg=colors.TEXT_TITLE, bg=BG
        ).pack(anchor="w", padx=25, pady=(18, 8))

        controls = tk.Frame(self.window, bg=BG)
        controls.pack(fill="x", padx=25)

        # Se permite escribir cualquier mes además de elegir de la lista
        for label, variable in (("Mes de referencia", self.month_a),
                                ("Mes a comparar", self.month_b)):
            tk.Label(
                controls, text=label, bg=BG, font=typography.LABEL_BOLD
            ).pack(side="left", padx=(0, 6))

            combo = ttk.Combobox(
                controls, textvariable=variable, values=months, width=10
            )
            combo.pack(side="left", padx=(0, 18))
            combo.bind("<<ComboboxSelected>>", lambda event: self.refresh())
            combo.bind("<Return>", lambda event: self.refresh())

        tk.Button(
            controls, text="Comparar", command=self.refresh,
            font=typography.LABEL_BOLD, bg=colors.PRIMARY, fg=colors.TEXT_ON_ACCENT,
            relief="flat", padx=16, pady=6, cursor="hand2"
        ).pack(side="left")

    def _build_summary(self):

        frame = tk.Frame(self.window, bg=BG)
        frame.pack(fill="x", padx=25, pady=(12, 0))

        columns = ("concept", "a", "b", "diff", "pct")
        self.table = ttk.Treeview(
            frame, columns=columns, show="headings",
            height=10, selectmode="none"
        )

        for key, text, width, anchor in (
            ("concept", "Concepto", 200, "w"),
            ("a", "Referencia", 130, "e"),
            ("b", "Comparado", 130, "e"),
            ("diff", "Diferencia", 130, "e"),
            ("pct", "Variación", 100, "e"),
        ):
            self.table.heading(key, text=text)
            self.table.column(key, width=width, anchor=anchor)

        self.table.tag_configure("good", foreground=GOOD)
        self.table.tag_configure("bad", foreground=BAD)
        self.table.tag_configure("total", font=typography.LABEL_BOLD)

        self.table.pack(fill="x")

        self.insights_label = tk.Label(
            self.window, text="", bg=BG, fg=colors.TEXT,
            font=typography.LABEL, justify="left", anchor="w",
            wraplength=1000
        )
        self.insights_label.pack(fill="x", padx=27, pady=(8, 0))

    def _build_chart_area(self):

        self.chart_frame = tk.Frame(self.window, bg=BG)
        self.chart_frame.pack(fill="both", expand=True, padx=15, pady=10)

    def refresh(self):

        try:
            month_a = parse_month(self.month_a.get())
            month_b = parse_month(self.month_b.get())

        except ValueError as error:
            messagebox.showerror("Mes no válido", str(error), parent=self.window)
            return

        self.month_a.set(month_a)
        self.month_b.set(month_b)

        try:
            comparison = compare_months(month_a, month_b)
            series = get_monthly_series(max(month_a, month_b), 12)

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se han podido calcular las estadísticas:\n{error}",
                parent=self.window
            )
            return

        self._fill_table(comparison)

        self.insights_label.config(text="  ".join(comparison["insights"]))

        self._draw_chart(comparison, series)

    def _fill_table(self, comparison):

        for item in self.table.get_children():
            self.table.delete(item)

        totals = comparison["totals"]

        # En los gastos subir es malo; en ingresos y ahorro es bueno
        rows = (
            ("Ingresos", totals["income"], True),
            ("Gastos", totals["expenses"], False),
            ("Ahorro", totals["savings"], True),
        )

        for name, data, higher_is_better in rows:
            self.table.insert("", "end", values=(
                name, _money(data["a"]), _money(data["b"]),
                _signed(data["diff"]), _percent(data["pct"])
            ), tags=self._tags(data["diff"], higher_is_better) + ("total",))

        rate_a = comparison["a"]["savings_rate"]
        rate_b = comparison["b"]["savings_rate"]

        self.table.insert("", "end", values=(
            "Tasa de ahorro",
            "—" if rate_a is None else f"{rate_a:.1f}%",
            "—" if rate_b is None else f"{rate_b:.1f}%",
            "", ""
        ))

        for item in comparison["categories"][:6]:
            self.table.insert("", "end", values=(
                f"   Gasto en {item['category']}",
                _money(item["a"]), _money(item["b"]),
                _signed(item["diff"]), _percent(item["pct"])
            ), tags=self._tags(item["diff"], False))

    @staticmethod
    def _tags(diff, higher_is_better):

        if diff == 0:
            return ()

        good = (diff > 0) == higher_is_better

        return ("good",) if good else ("bad",)

    def _draw_chart(self, comparison, series):

        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()

        figure = build_comparison_figure(comparison, series)

        self.canvas = FigureCanvasTkAgg(figure, master=self.chart_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
