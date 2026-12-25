"""Pantalla de estadísticas: comparación entre dos meses."""

from tkinter import messagebox, ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from services.statistics import compare_months, get_monthly_series
from services.validators import current_month, shift_month
from theme import typography
from ui.components.month_selector import MonthSelector
from ui.components.style import font, pair
from ui.components.table_style import apply_table_style, configure_delta_tags
from ui.view_logic import comparison_rows
from visualization.stats_charts import build_comparison_figure


class StatisticsView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.frame = self
        self._chart_canvas = None

        apply_table_style()

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            inner, text="Estadísticas", anchor="w",
            font=font(typography.TITLE_WINDOW),
            text_color=pair("TEXT_TITLE"),
        ).pack(anchor="w")

        controls = ctk.CTkFrame(inner, fg_color="transparent")
        controls.pack(fill="x", pady=(10, 10))

        current = current_month()

        self.reference = MonthSelector(
            controls, label="Mes de referencia",
            month=shift_month(current, -1), on_change=self._on_month_changed,
        )
        self.reference.pack(side="left", padx=(0, 24))

        self.compared = MonthSelector(
            controls, label="Mes a comparar",
            month=current, on_change=self._on_month_changed,
        )
        self.compared.pack(side="left")

        table_box = ctk.CTkFrame(
            inner, corner_radius=12, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )
        table_box.pack(fill="x")

        self.table = ttk.Treeview(
            table_box, columns=("concept", "a", "b", "diff", "pct"),
            show="headings", height=10, selectmode="none",
        )

        for key, title, width, anchor in (
            ("concept", "Concepto", 220, "w"),
            ("a", "Referencia", 130, "e"),
            ("b", "Comparado", 130, "e"),
            ("diff", "Diferencia", 130, "e"),
            ("pct", "Variación", 100, "e"),
        ):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor=anchor)

        configure_delta_tags(self.table)
        self.table.pack(fill="x", padx=10, pady=10)

        self._insights = ctk.CTkLabel(
            inner, text="", anchor="w", justify="left", wraplength=980,
            font=font(typography.LABEL), text_color=pair("TEXT"),
        )
        self._insights.pack(fill="x", pady=(10, 0))

        self._chart_frame = ctk.CTkFrame(inner, fg_color="transparent")
        self._chart_frame.pack(fill="both", expand=True, pady=(8, 0))

    def _on_month_changed(self, month=None):
        self.refresh()

    def apply_theme(self):
        """Reaplica los colores de la tabla tras cambiar de tema."""
        configure_delta_tags(self.table)

    def refresh(self):
        """Recalcula la comparación con los meses seleccionados."""

        month_a = self.reference.get_month()
        month_b = self.compared.get_month()

        try:
            comparison = compare_months(month_a, month_b)
            series = get_monthly_series(max(month_a, month_b), 12)

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se han podido calcular las estadísticas:\n{error}",
                parent=self.winfo_toplevel(),
            )
            return

        for row in self.table.get_children():
            self.table.delete(row)

        for values, tags in comparison_rows(comparison):
            self.table.insert("", "end", values=values, tags=tags)

        self._insights.configure(text="  ".join(comparison["insights"]))

        self._draw_chart(comparison, series)

    def _draw_chart(self, comparison, series):

        if self._chart_canvas is not None:
            self._chart_canvas.get_tk_widget().destroy()

        figure = build_comparison_figure(comparison, series)

        self._chart_canvas = FigureCanvasTkAgg(figure, master=self._chart_frame)
        self._chart_canvas.draw()
        self._chart_canvas.get_tk_widget().pack(fill="both", expand=True)