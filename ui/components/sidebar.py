import customtkinter as ctk

from theme import typography
from ui.components.style import font, pair


class Sidebar(ctk.CTkFrame):
    """Barra lateral de navegación.

    `items` es una lista de (clave, texto, función). `set_active` resalta
    el elemento de la vista que se está mostrando.
    """

    def __init__(self, master, title, items, width=220):
        super().__init__(
            master, width=width, corner_radius=0, fg_color=pair("SIDEBAR")
        )
        self.pack_propagate(False)

        ctk.CTkLabel(
            self, text=title, justify="left", anchor="w",
            font=font(typography.TITLE_WINDOW),
            text_color=pair("SIDEBAR_TEXT"),
        ).pack(anchor="w", padx=22, pady=(28, 24))

        self._buttons = {}

        for key, text, command in items:
            button = ctk.CTkButton(
                self, text=text, command=command,
                anchor="w", height=40, corner_radius=8,
                fg_color="transparent",
                hover_color=pair("SIDEBAR_HOVER"),
                text_color=pair("SIDEBAR_TEXT"),
                font=font(typography.BODY),
            )
            button.pack(fill="x", padx=12, pady=2)
            self._buttons[key] = button

    def set_active(self, key):
        """Resalta un elemento (los demás vuelven a ser transparentes)."""

        for name, button in self._buttons.items():
            button.configure(
                fg_color=pair("SIDEBAR_HOVER") if name == key else "transparent"
            )

    
    def add_switch(self, text, command, initial=False):
        """Interruptor fijo en la parte inferior (por ejemplo, modo oscuro)."""

        switch = ctk.CTkSwitch(
            self, text=text, command=command,
            font=font(typography.LABEL),
            text_color=pair("SIDEBAR_TEXT"),
        )

        if initial:
            switch.select()

        switch.pack(side="bottom", anchor="w", padx=22, pady=24)

        return switch