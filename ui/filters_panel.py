import customtkinter as ctk

from services.transaction_filters import get_filter_categories
from theme import typography
from ui.components.style import font, pair


class FiltersPanel(ctk.CTkFrame):
    """Barra de búsqueda y filtros de movimientos.

    `on_apply(filtros)` recibe un diccionario con las claves que espera
    services.transaction_filters.filter_transactions; `on_clear()` se llama
    al limpiar.
    """

    def __init__(self, master, on_apply, on_clear):
        super().__init__(
            master, corner_radius=12, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )

        self._on_apply = on_apply
        self._on_clear = on_clear

        self.grid_columnconfigure((0, 1), weight=1, uniform="a")
        self.grid_columnconfigure((2, 3), weight=1, uniform="b")
        self.grid_columnconfigure(4, weight=2)

        self.type_box = self._combo("Tipo", 0, ["Todos", "Ingreso", "Gasto"])
        self.category_box = self._combo("Categoría", 1, ["Todas"])
        self.start_entry = self._entry("Desde", 2, "AAAA-MM-DD")
        self.end_entry = self._entry("Hasta", 3, "AAAA-MM-DD")
        self.search_entry = self._entry("Descripción", 4, "Buscar texto...")

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=1, column=5, padx=(4, 12), pady=(2, 12))

        ctk.CTkButton(
            buttons, text="Buscar", width=84, command=self.apply_filters,
            fg_color=pair("PRIMARY"), text_color=pair("TEXT_ON_ACCENT"),
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            buttons, text="Limpiar", width=84, command=self.clear_filters,
            fg_color=pair("BUTTON_NEUTRAL"), text_color=pair("TEXT"),
            hover_color=pair("BORDER"),
        ).pack(side="left", padx=2)

        self.refresh_categories()

    def _label(self, text, column):
        ctk.CTkLabel(
            self, text=text, anchor="w",
            font=font(typography.SMALL_BOLD), text_color=pair("TEXT_MUTED"),
        ).grid(row=0, column=column, sticky="w", padx=(12, 4), pady=(10, 0))

    def _combo(self, label, column, values):
        self._label(label, column)
        combo = ctk.CTkComboBox(self, values=values, state="readonly")
        combo.grid(row=1, column=column, sticky="ew", padx=(12, 4), pady=(2, 12))
        combo.set(values[0])
        return combo

    def _entry(self, label, column, placeholder):
        self._label(label, column)
        entry = ctk.CTkEntry(self, placeholder_text=placeholder)
        entry.grid(row=1, column=column, sticky="ew", padx=(12, 4), pady=(2, 12))
        entry.bind("<Return>", lambda event: self.apply_filters())
        return entry

    # --------------------------------------------------------------- acciones
    def get_filters(self):
        return {
            "transaction_type": self.type_box.get(),
            "category": self.category_box.get(),
            "start_date": self.start_entry.get().strip(),
            "end_date": self.end_entry.get().strip(),
            "search_text": self.search_entry.get().strip(),
        }

    def apply_filters(self):
        self._on_apply(self.get_filters())

    def clear_filters(self):
        self.type_box.set("Todos")
        self.category_box.set("Todas")

        for entry in (self.start_entry, self.end_entry, self.search_entry):
            entry.delete(0, "end")

        self._on_clear()

    def refresh_categories(self):
        """Actualiza la lista de categorías conservando la elegida."""

        values = ["Todas"] + get_filter_categories()
        current = self.category_box.get()

        self.category_box.configure(values=values)

        if current not in values:
            self.category_box.set("Todas")