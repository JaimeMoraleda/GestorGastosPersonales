import customtkinter as ctk

from services.validators import current_month, parse_month, shift_month
from theme import typography
from ui.components.style import font, pair
from ui.view_logic import read_month


class MonthSelector(ctk.CTkFrame):
    """Selector de mes: ◀ [AAAA-MM] ▶ y «Hoy».

    `on_change(mes)` se llama cuando el mes cambia por cualquier vía
    (flechas, «Hoy» o escribiendo y pulsando Intro). Un texto no válido
    marca el campo en rojo y conserva el último mes correcto.
    """

    def __init__(self, master, month=None, label=None, on_change=None):
        super().__init__(master, fg_color="transparent")

        self._on_change = on_change
        self._month = parse_month(month) if month else current_month()

        if label:
            ctk.CTkLabel(
                self, text=label, font=font(typography.LABEL_BOLD),
                text_color=pair("TEXT"),
            ).pack(side="left", padx=(0, 8))

        self._button(self, "◀", lambda: self._shift(-1), 34)

        self._entry = ctk.CTkEntry(self, width=92, justify="center")
        self._entry.pack(side="left", padx=4)
        self._entry.insert(0, self._month)
        self._normal_border = self._entry.cget("border_color")
        self._entry.bind("<Return>", self._commit)
        self._entry.bind("<FocusOut>", self._commit)

        self._button(self, "▶", lambda: self._shift(1), 34)
        self._button(self, "Hoy", self._go_today, 52)

    @staticmethod
    def _button(parent, text, command, width):
        ctk.CTkButton(
            parent, text=text, command=command, width=width, height=30,
            fg_color=pair("BUTTON_NEUTRAL"), text_color=pair("TEXT"),
            hover_color=pair("BORDER"),
        ).pack(side="left", padx=2)

    # --------------------------------------------------------------- API
    def get_month(self):
        """Último mes válido ('AAAA-MM')."""
        return self._month

    def set_month(self, month, notify=True):
        """Cambia el mes (lanza ValueError si no es válido)."""

        month = parse_month(month)
        changed = month != self._month

        self._month = month
        self._entry.delete(0, "end")
        self._entry.insert(0, month)
        self._entry.configure(border_color=self._normal_border)

        if changed and notify and self._on_change:
            self._on_change(month)

    # ------------------------------------------------------------ eventos
    def _commit(self, event=None):
        month = read_month(self._entry.get())

        if month is None:
            self._entry.configure(border_color=pair("DANGER"))
            return

        self.set_month(month)

    def _shift(self, delta):
        try:
            self.set_month(shift_month(self._month, delta))
        except ValueError:
            pass  # fuera del rango de años permitido

    def _go_today(self):
        self.set_month(current_month())