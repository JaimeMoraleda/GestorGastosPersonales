"""Pantalla de gráficos: visión general de los gastos."""

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from services.category_colors import get_color_maps
from services.statistics import get_monthly_series, get_overview_data
from theme import typography
from ui.components.empty_state import EmptyState
from ui.components.style import font, pair
from visualization.charts import build_overview_figure


class ChartsView(ctk.CTkFrame):

    def __init__(self, parent, on_open_transactions=None):
        super().__init__(parent, fg_color="transparent")

        self.frame = self
        self._chart_canvas = None
        self._on_open_transactions = on_open_transactions

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            inner, text="Gráficos", anchor="w",
            font=font(typography.TITLE_WINDOW), text_color=pair("TEXT_TITLE"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner, text="Visión general de todos tus movimientos", anchor="w",
            font=font(typography.BODY), text_color=pair("TEXT_MUTED"),
        ).pack(anchor="w", pady=(0, 10))

        self._card = ctk.CTkFrame(
            inner, corner_radius=12, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )
        self._card.pack(fill="both", expand=True)

    def _clear(self):

        if self._chart_canvas is not None:
            self._chart_canvas.get_tk_widget().destroy()
            self._chart_canvas = None

        for child in self._card.winfo_children():
            child.destroy()

    def refresh(self):
        """Redibuja los gráficos (también tras cambiar de tema)."""

        self._clear()

        data = get_overview_data()

        if not data["has_data"]:
            EmptyState(
                self._card,
                "Todavía no hay datos que mostrar",
                "Cuando registres ingresos y gastos, aquí verás el reparto "
                "por categorías y la evolución mensual.",
                action_text="Ir a Movimientos" if self._on_open_transactions else None,
                action=self._on_open_transactions,
            ).pack(expand=True)
            return

        figure = build_overview_figure(
            data, get_monthly_series(months=12),
            category_colors=get_color_maps()["expense"],
        )

        self._chart_canvas = FigureCanvasTkAgg(figure, master=self._card)
        self._chart_canvas.draw()
        self._chart_canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)