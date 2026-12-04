
import tkinter as tk
from tkinter import ttk

from services.transaction_filters import get_filter_categories
from theme import colors, typography


class FiltersPanel:

    def __init__(self, parent, on_apply, on_clear):

        self.parent = parent
        self.on_apply = on_apply
        self.on_clear = on_clear

        self.frame = tk.LabelFrame(
            parent,
            text="Buscar y filtrar movimientos",
            font=typography.LABEL_BOLD,
            fg=colors.TEXT_TITLE,
            bg=colors.BACKGROUND,
            padx=12,
            pady=10
        )

        self.create_widgets()

    def create_widgets(self):

        # Tipo de movimiento
        tk.Label(
            self.frame,
            text="Tipo",
            font=typography.SMALL_BOLD,
            bg=colors.BACKGROUND
        ).grid(row=0, column=0, sticky="w", padx=5)

        self.type_combo = ttk.Combobox(
            self.frame,
            values=["Todos", "Ingreso", "Gasto"],
            state="readonly",
            width=12
        )

        self.type_combo.set("Todos")
        self.type_combo.grid(row=1, column=0, padx=5, pady=(4, 8))

        # Categoría
        tk.Label(
            self.frame,
            text="Categoría",
            font=typography.SMALL_BOLD,
            bg=colors.BACKGROUND
        ).grid(row=0, column=1, sticky="w", padx=5)

        self.category_combo = ttk.Combobox(
            self.frame,
            values=["Todas"] + get_filter_categories(),
            state="readonly",
            width=17
        )

        self.category_combo.set("Todas")
        self.category_combo.grid(row=1, column=1, padx=5, pady=(4, 8))

        # Fecha inicial
        tk.Label(
            self.frame,
            text="Desde",
            font=typography.SMALL_BOLD,
            bg=colors.BACKGROUND
        ).grid(row=0, column=2, sticky="w", padx=5)

        self.start_date_entry = ttk.Entry(
            self.frame,
            width=13
        )

        self.start_date_entry.grid(
            row=1,
            column=2,
            padx=5,
            pady=(4, 8)
        )

        self.start_date_entry.insert(0, "")

        # Fecha final
        tk.Label(
            self.frame,
            text="Hasta",
            font=typography.SMALL_BOLD,
            bg=colors.BACKGROUND
        ).grid(row=0, column=3, sticky="w", padx=5)

        self.end_date_entry = ttk.Entry(
            self.frame,
            width=13
        )

        self.end_date_entry.grid(
            row=1,
            column=3,
            padx=5,
            pady=(4, 8)
        )

        # Búsqueda por descripción
        tk.Label(
            self.frame,
            text="Descripción",
            font=typography.SMALL_BOLD,
            bg=colors.BACKGROUND
        ).grid(row=0, column=4, sticky="w", padx=5)

        self.search_entry = ttk.Entry(
            self.frame,
            width=18
        )

        self.search_entry.grid(
            row=1,
            column=4,
            padx=5,
            pady=(4, 8)
        )

        # Botón aplicar
        tk.Button(
            self.frame,
            text="Buscar",
            command=self.apply_filters,
            font=typography.SMALL_BOLD,
            bg=colors.PRIMARY,
            fg=colors.TEXT_ON_ACCENT,
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2"
        ).grid(
            row=1,
            column=5,
            padx=(8, 4),
            pady=(4, 8)
        )

        # Botón limpiar
        tk.Button(
            self.frame,
            text="Limpiar",
            command=self.clear_filters,
            font=typography.SMALL_BOLD,
            bg=colors.BUTTON_NEUTRAL,
            fg=colors.TEXT,
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2"
        ).grid(
            row=1,
            column=6,
            padx=4,
            pady=(4, 8)
        )

    def apply_filters(self):

        filters = {
            "transaction_type": self.type_combo.get(),
            "category": self.category_combo.get(),
            "start_date": self.start_date_entry.get().strip(),
            "end_date": self.end_date_entry.get().strip(),
            "search_text": self.search_entry.get().strip()
        }

        self.on_apply(filters)

    def clear_filters(self):

        self.type_combo.set("Todos")
        self.category_combo.set("Todas")
        self.start_date_entry.delete(0, tk.END)
        self.end_date_entry.delete(0, tk.END)
        self.search_entry.delete(0, tk.END)

        self.on_clear()

    def refresh_categories(self):

        categories = get_filter_categories()

        self.category_combo["values"] = ["Todas"] + categories
