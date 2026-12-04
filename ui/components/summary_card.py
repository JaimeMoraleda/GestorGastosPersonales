import customtkinter as ctk

from theme import typography
from ui.components.logic import format_amount
from ui.components.style import font, pair


class SummaryCard(ctk.CTkFrame):
    """Tarjeta con un título y una cifra (ingresos, gastos, ahorro...)."""

    def __init__(self, master, title, accent="PRIMARY", amount=0.0):
        super().__init__(
            master,
            corner_radius=12,
            fg_color=pair("SURFACE"),
            border_width=1,
            border_color=pair("BORDER"),
        )

        self._accent = accent

        self._title = ctk.CTkLabel(
            self, text=title,
            font=font(typography.CARD_TITLE),
            text_color=pair("TEXT_MUTED"),
        )
        self._title.pack(anchor="w", padx=18, pady=(14, 0))

        self._value = ctk.CTkLabel(
            self, text="",
            font=font(typography.CARD_VALUE),
            text_color=pair(accent),
        )
        self._value.pack(anchor="w", padx=18, pady=(0, 14))

        self.set_amount(amount)

    def set_title(self, title):
        self._title.configure(text=title)

    def set_amount(self, amount, accent=None):
        """Muestra un importe; `accent` cambia el color (nombre del tema)."""

        if accent is not None:
            self._accent = accent
            self._value.configure(text_color=pair(accent))

        self._value.configure(text=format_amount(amount))