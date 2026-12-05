"""Ventana principal: barra lateral y zona de contenido con las vistas."""

import customtkinter as ctk

from ui.budget_window import BudgetWindow
from ui.components.sidebar import Sidebar
from ui.components.style import apply_mode, pair
from ui.home_view import HomeView
from ui.navigation import Navigator
from ui.statistics_window import StatisticsWindow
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

        self.budget_window = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Las entradas con ↗ abren una ventana aparte (provisional: pasarán
        # a ser vistas de la barra lateral en el siguiente paso).
        self.sidebar = Sidebar(
            self,
            "Gestor de\nGastos",
            [
                ("home", "Inicio", lambda: self.show_view("home")),
                ("transactions", "Movimientos",
                 lambda: self.show_view("transactions")),
                ("budgets", "Presupuestos  ↗", self.open_budget_window),
                ("statistics", "Estadísticas  ↗", self.open_statistics_window),
                ("charts", "Gráficos  ↗", self.open_charts_window),
            ],
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")

        self.home = HomeView(
            self.content, on_open_budgets=self.open_budget_window
        )
        self.transactions = TransactionsView(
            self.content, self, on_data_changed=self.on_data_changed
        )

        self.navigator = Navigator(
            {"home": self.home, "transactions": self.transactions},
            on_change=self.sidebar.set_active,
        )

        self.show_view("home")

    # ------------------------------------------------------------ navegación
    def show_view(self, name):
        self.navigator.show(name)

    # --------------------------------------------------------------- datos
    def on_data_changed(self):
        """Los movimientos han cambiado: se actualiza la ventana de
        presupuestos si está abierta (Inicio se recarga al mostrarse)."""

        if self._budget_window_is_open():
            self.budget_window.refresh()

    # ----------------------------------------------------- ventanas aparte
    def _budget_window_is_open(self):
        return (
            self.budget_window is not None
            and self.budget_window.window.winfo_exists()
        )

    def open_budget_window(self):

        if self._budget_window_is_open():
            self.budget_window.window.lift()
            self.budget_window.refresh()
            return

        self.budget_window = BudgetWindow(self)

    def open_statistics_window(self):
        StatisticsWindow(self)

    def open_charts_window(self):
        show_charts_window(self)