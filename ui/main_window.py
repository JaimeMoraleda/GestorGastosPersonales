"""Ventana principal: barra lateral y zona de contenido con las vistas."""

import customtkinter as ctk

from services.settings import get_theme_mode, set_theme_mode
from ui.budgets_view import BudgetsView
from ui.categories_view import CategoriesView
from ui.charts_view import ChartsView
from ui.components.sidebar import Sidebar
from ui.components.style import apply_mode, pair
from ui.components.table_style import apply_table_style
from ui.home_view import HomeView
from ui.navigation import Navigator
from ui.statistics_view import StatisticsView
from ui.transactions_view import TransactionsView


class MainWindow(ctk.CTk):

    def __init__(self):
        super().__init__()

        mode = get_theme_mode()
        apply_mode(mode)

        self.title("Gestor de Gastos Personales")
        self.geometry("1280x780")
        self.minsize(1050, 650)
        self.configure(fg_color=pair("BACKGROUND"))

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = Sidebar(
            self,
            "Gestor de\nGastos",
            [
                ("home", "Inicio", lambda: self.show_view("home")),
                ("transactions", "Movimientos",
                 lambda: self.show_view("transactions")),
                ("budgets", "Presupuestos",
                 lambda: self.show_view("budgets")),
                 ("categories", "Categorías",
                 lambda: self.show_view("categories")),
                ("statistics", "Estadísticas",
                 lambda: self.show_view("statistics")),
                ("charts", "Gráficos", lambda: self.show_view("charts")),
            ],
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.dark_switch = self.sidebar.add_switch(
            "Modo oscuro", self.toggle_dark_mode, initial=(mode == "dark")
        )

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")

        self.navigator = Navigator(
            {
                "home": HomeView(
                    self.content,
                    on_open_budgets=lambda: self.show_view("budgets"),
                ),
                "transactions": TransactionsView(self.content),
                "budgets": BudgetsView(self.content),
                "categories": CategoriesView(self.content),
                "statistics": StatisticsView(self.content),
                "charts": ChartsView(
                    self.content,
                    on_open_transactions=lambda: self.show_view("transactions"),
                ),
            },
            on_change=self.sidebar.set_active,
        )

        self.show_view("home")

    def show_view(self, name):
        self.navigator.show(name)

    def toggle_dark_mode(self):
        """Cambia entre claro y oscuro, lo recuerda y repinta lo que no se
        adapta solo (tablas y gráficos)."""

        mode = "dark" if self.dark_switch.get() else "light"

        apply_mode(mode)

        try:
            set_theme_mode(mode)
        except OSError:
            pass  # sin permisos de escritura: el modo solo dura esta sesión

        apply_table_style()

        for view in self.navigator.views():
            apply_theme = getattr(view, "apply_theme", None)

            if callable(apply_theme):
                apply_theme()

        self.navigator.refresh_current()