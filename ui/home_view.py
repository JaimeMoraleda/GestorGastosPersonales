"""Pantalla de inicio (provisional): resumen del mes y presupuestos."""

import customtkinter as ctk

from services.budget_manager import get_budget_summary
from services.category_colors import get_color_maps, stored_color
from services.statistics import get_monthly_summary
from services.validators import current_month, month_label
from theme import typography
from theme.category_colors import category_color_pair
from ui.components.empty_state import EmptyState
from ui.components.logic import budget_detail
from ui.components.progress_bar import BudgetProgress
from ui.components.style import font, pair
from ui.components.summary_card import SummaryCard


class HomeView(ctk.CTkFrame):

    def __init__(self, parent, on_open_budgets=None):
        super().__init__(parent, fg_color="transparent")

        self.frame = self
        self._on_open_budgets = on_open_budgets

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            inner, text="Inicio", anchor="w",
            font=font(typography.TITLE_WINDOW),
            text_color=pair("TEXT_TITLE"),
        ).pack(anchor="w")

        self._month_label = ctk.CTkLabel(
            inner, text="", anchor="w",
            font=font(typography.BODY),
            text_color=pair("TEXT_MUTED"),
        )
        self._month_label.pack(anchor="w", pady=(0, 14))

        cards = ctk.CTkFrame(inner, fg_color="transparent")
        cards.pack(fill="x")
        cards.grid_columnconfigure((0, 1, 2), weight=1, uniform="cards")

        self._income = SummaryCard(cards, "INGRESOS DEL MES", "INCOME")
        self._expenses = SummaryCard(cards, "GASTOS DEL MES", "EXPENSE")
        self._savings = SummaryCard(cards, "AHORRO DEL MES", "SAVINGS")

        for column, card in enumerate(
            (self._income, self._expenses, self._savings)
        ):
            card.grid(row=0, column=column, sticky="nsew", padx=5)

        panel = ctk.CTkFrame(
            inner, corner_radius=12, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )
        panel.pack(fill="both", expand=True, pady=(18, 0))

        ctk.CTkLabel(
            panel, text="Presupuestos del mes", anchor="w",
            font=font(typography.HEADING),
            text_color=pair("TEXT_TITLE"),
        ).pack(anchor="w", padx=20, pady=(16, 4))

        self._budget_rows = ctk.CTkFrame(panel, fg_color="transparent")
        self._budget_rows.pack(fill="both", expand=True, padx=20, pady=(0, 16))

    def refresh(self):
        """Recarga los datos del mes actual."""

        month = current_month()

        self._month_label.configure(text=month_label(month).capitalize())

        summary = get_monthly_summary(month)

        self._income.set_amount(summary["income"])
        self._expenses.set_amount(summary["expenses"])
        self._savings.set_amount(
            summary["savings"],
            accent="DANGER" if summary["savings"] < 0 else "SAVINGS",
        )

        for child in self._budget_rows.winfo_children():
            child.destroy()

        budgets = get_budget_summary(month)["items"]

        if not budgets:
            EmptyState(
                self._budget_rows,
                "No hay presupuestos este mes",
                "Los presupuestos te avisan cuando te acercas al límite "
                "de gasto de una categoría.",
                action_text=(
                    "Crear presupuestos" if self._on_open_budgets else None
                ),
                action=self._on_open_budgets,
            ).pack(fill="x")
            return

        color_map = get_color_maps()["expense"]

        for item in budgets:
            bar = BudgetProgress(
                self._budget_rows, item["category"],
                marker=category_color_pair(
                    item["category"], stored_color(color_map, item["category"])
                ),
            )
            bar.pack(fill="x", pady=(10, 2))
            bar.update_progress(
                item["percent"], item["status"], detail=budget_detail(item)
            )