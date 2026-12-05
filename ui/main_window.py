"""Ventana principal: barra lateral y zona de contenido con las vistas."""

import customtkinter as ctk

from ui.budgets_view import BudgetsView
from ui.components.sidebar import Sidebar
from ui.components.style import apply_mode, pair
from ui.home_view import HomeView
from ui.navigation import Navigator
from ui.statistics_view import StatisticsView
from ui.transactions_view import TransactionsView
from visualization.charts import show_charts_window


class MainWindow(ctk.CTk):

    def __init__(self):
        super().__init__()

        apply_mode("light")

        self.title("Gestor de Gastos Personales")
        self.geometry("1280x780")
        self.minsize(1050, 650)
        self.configure(fg_color=pair("BACKGROUND"))

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # «Gráficos ↗» abre una ventana aparte (se rediseña en el paso 1.5).
        self.sidebar = Sidebar(
            self,
            "Gestor de\nGastos",
            [
                ("home", "Inicio", lambda: self.show_view("home")),
                ("transactions", "Movimientos",
                 lambda: self.show_view("transactions")),
                ("budgets", "Presupuestos",
                 lambda: self.show_view("budgets")),
                ("statistics", "Estadísticas",
                 lambda: self.show_view("statistics")),
                ("charts", "Gráficos  ↗", self.open_charts_window),
            ],
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")

        self.navigator = Navigator(
            {
                "home": HomeView(
                    self.content,
                    on_open_budgets=lambda: self.show_view("budgets"),
                ),
                "transactions": TransactionsView(self.content, self),
                "budgets": BudgetsView(self.content),
                "statistics": StatisticsView(self.content),
            },
            on_change=self.sidebar.set_active,
        )

        self.show_view("home")

    def show_view(self, name):
        self.navigator.show(name)

    def open_charts_window(self):
        show_charts_window(self)