"""Pantalla de movimientos: resumen, filtros y tabla ordenable."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from constants import EXPENSE, INCOME
from services.category_colors import get_color_maps, stored_color
from services.expense_manager import find_transaction, remove_transaction
from services.statistics import summarize_transactions
from services.transaction_filters import filter_transactions
from theme import typography
from theme.category_colors import category_color
from ui.components.color_dots import DotImages
from ui.components.empty_state import EmptyState
from ui.components.style import font, pair
from ui.components.summary_card import SummaryCard
from ui.components.table_style import apply_table_style, configure_transaction_tags
from ui.dialogs.transaction_dialog import TransactionDialog
from ui.filters_panel import FiltersPanel
from ui.view_logic import (
    COLUMN_TITLES,
    empty_transactions_message,
    filters_active,
    heading_text,
    next_sort,
    sort_transactions,
    transaction_row,
)


class TransactionsView(ctk.CTkFrame):

    def __init__(self, parent, on_data_changed=None):
        super().__init__(parent, fg_color="transparent")

        self.frame = self
        self.on_data_changed = on_data_changed or (lambda: None)

        self.filters = None      # últimos filtros aplicados (None = ninguno)
        self._sort = None        # (columna, descendente) o None = orden por defecto
        self._dots = DotImages()

        apply_table_style()

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            inner, text="Movimientos", anchor="w",
            font=font(typography.TITLE_WINDOW), text_color=pair("TEXT_TITLE"),
        ).pack(anchor="w")

        self._subtitle = ctk.CTkLabel(
            inner, text="", anchor="w",
            font=font(typography.BODY), text_color=pair("TEXT_MUTED"),
        )
        self._subtitle.pack(anchor="w", pady=(0, 10))

        cards = ctk.CTkFrame(inner, fg_color="transparent")
        cards.pack(fill="x")
        cards.grid_columnconfigure((0, 1, 2), weight=1, uniform="cards")

        self._income = SummaryCard(cards, "INGRESOS", "INCOME")
        self._expenses = SummaryCard(cards, "GASTOS", "EXPENSE")
        self._balance = SummaryCard(cards, "AHORRO", "SAVINGS")

        for column, card in enumerate((self._income, self._expenses, self._balance)):
            card.grid(row=0, column=column, sticky="nsew", padx=5)

        actions = ctk.CTkFrame(inner, fg_color="transparent")
        actions.pack(fill="x", pady=(14, 10))

        self._action(actions, "+ Añadir ingreso", lambda: self.add(INCOME), "SUCCESS")
        self._action(actions, "+ Añadir gasto", lambda: self.add(EXPENSE), "DANGER")
        self._action(actions, "Editar", self.edit_selected, "PRIMARY")
        self._action(
            actions, "Eliminar", self.delete_selected, "BUTTON_NEUTRAL",
            text_color="TEXT",
        )

        self.filters_panel = FiltersPanel(inner, self.apply_filters, self.clear_filters)
        self.filters_panel.pack(fill="x", pady=(0, 12))

        self._table_card = ctk.CTkFrame(
            inner, corner_radius=12, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )
        self._table_card.pack(fill="both", expand=True)

        self._build_table(self._table_card)

        self._empty_holder = ctk.CTkFrame(self._table_card, fg_color="transparent")

    # ------------------------------------------------------------------ tabla
    @staticmethod
    def _action(parent, text, command, color, text_color="TEXT_ON_ACCENT"):
        ctk.CTkButton(
            parent, text=text, command=command, height=36,
            fg_color=pair(color), text_color=pair(text_color),
        ).pack(side="left", padx=(0, 8))

    def _build_table(self, parent):

        self._table_box = ctk.CTkFrame(parent, fg_color="transparent")
        self._table_box.pack(fill="both", expand=True, padx=10, pady=10)

                # La categoría va en la primera columna (#0) para mostrar su punto de color
        data_columns = tuple(c for c in COLUMN_TITLES if c != "category")

        self.table = ttk.Treeview(
            self._table_box, columns=data_columns,
            displaycolumns=("date", "type", "description", "amount", "id"),
            show="tree headings", selectmode="browse",
        )

        self.table.heading(
            "#0", text=COLUMN_TITLES["category"],
            command=lambda: self.sort_by("category"),
        )
        self.table.column("#0", width=190, anchor="w", stretch=False)

        for column, width, anchor in (
            ("id", 55, "center"), ("date", 110, "center"),
            ("type", 95, "center"),
            ("description", 260, "w"), ("amount", 110, "e"),
        ):
            
            self.table.heading(
                column, text=COLUMN_TITLES[column],
                command=lambda c=column: self.sort_by(c),
            )
            self.table.column(column, width=width, anchor=anchor)

        configure_transaction_tags(self.table)

        self._scrollbar = ttk.Scrollbar(
            self._table_box, orient="vertical", command=self.table.yview
        )
        self.table.configure(yscrollcommand=self._scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True)
        self._scrollbar.pack(side="right", fill="y")

        self.table.bind("<Double-1>", lambda event: self.edit_selected())

    def _show_table(self):
        self._empty_holder.pack_forget()

        if not self._table_box.winfo_ismapped():
            self._table_box.pack(fill="both", expand=True, padx=10, pady=10)

    def _show_empty(self, has_filters):

        self._table_box.pack_forget()

        for child in self._empty_holder.winfo_children():
            child.destroy()

        title, message, action_text = empty_transactions_message(has_filters)

        EmptyState(
            self._empty_holder, title, message,
            action_text=action_text,
            action=self.filters_panel.clear_filters if action_text else None,
        ).pack(fill="x")

        self._empty_holder.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ datos
    def _window(self):
        return self.winfo_toplevel()

    def refresh(self):
        """La navegación lo llama cada vez que se muestra la pantalla."""
        self.load()

    def apply_theme(self):
        """Reaplica los colores de la tabla tras cambiar de tema."""
        configure_transaction_tags(self.table)

    def load(self):
        """Recarga la tabla y las tarjetas. Devuelve False si falla."""

        try:
            transactions = filter_transactions(**(self.filters or {}))

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se han podido cargar los datos:\n{error}",
                parent=self._window(),
            )
            return False

        self.filters_panel.refresh_categories()

        if self._sort is not None:
            transactions = sort_transactions(transactions, *self._sort)

        for row in self.table.get_children():
            self.table.delete(row)

        color_maps = get_color_maps()

        for transaction in transactions:
            values, tag = transaction_row(transaction)
            category = values[3]

            dot = self._dots.get(category_color(
                category,
                stored_color(color_maps.get(transaction[2], {}), category),
            ))

            self.table.insert(
                "", "end", iid=str(transaction[0]),
                text=category, image=dot,
                values=values[:3] + values[4:], tags=(tag,),
            )

        totals = summarize_transactions(transactions)

        self._income.set_amount(totals["income"])
        self._expenses.set_amount(totals["expenses"])
        self._balance.set_amount(
            totals["balance"],
            accent="DANGER" if totals["balance"] < 0 else "SAVINGS",
        )

        has_filters = filters_active(self.filters)

        self._subtitle.configure(
            text="Mostrando solo los movimientos filtrados" if has_filters else ""
        )

        if transactions:
            self._show_table()
        else:
            self._show_empty(has_filters)

        self.on_data_changed()

        return True

    # ---------------------------------------------------------------- filtros
    def apply_filters(self, filters):

        previous = self.filters
        self.filters = filters

        # Si los filtros no son válidos se conservan los anteriores; de lo
        # contrario cada recarga posterior volvería a fallar.
        if not self.load():
            self.filters = previous

    def clear_filters(self):
        self.filters = None
        self.load()

    # ------------------------------------------------------------------ orden
    def sort_by(self, column):

        self._sort = next_sort(self._sort, column)

        for name in COLUMN_TITLES:
            heading_id = "#0" if name == "category" else name
            self.table.heading(heading_id, text=heading_text(name, self._sort))

        self.load()

    # ----------------------------------------------------------------- acciones
    def add(self, transaction_type):
        TransactionDialog(
            self._window(), on_saved=self.load, transaction_type=transaction_type
        )

    def _selected_id(self, action):

        selected = self.table.selection()

        if not selected:
            messagebox.showwarning(
                "Ningún movimiento seleccionado",
                f"Selecciona un movimiento de la tabla antes de {action}.",
                parent=self._window(),
            )
            return None

        return int(selected[0])

    def edit_selected(self):

        transaction_id = self._selected_id("editarlo")

        if transaction_id is None:
            return

        transaction = find_transaction(transaction_id)

        if transaction is None:
            messagebox.showerror(
                "Error", "No se ha encontrado el movimiento seleccionado.",
                parent=self._window(),
            )
            self.load()
            return

        TransactionDialog(
            self._window(), on_saved=self.load, transaction=transaction
        )

    def delete_selected(self):

        transaction_id = self._selected_id("eliminarlo")

        if transaction_id is None:
            return

        if not messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Estás seguro de que quieres eliminar el movimiento con ID {transaction_id}?",
            parent=self._window(),
        ):
            return

        try:
            remove_transaction(transaction_id)

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido eliminar el movimiento:\n{error}",
                parent=self._window(),
            )
            self.load()
            return

        if self.load():
            messagebox.showinfo(
                "Movimiento eliminado",
                "El movimiento se ha eliminado correctamente.",
                parent=self._window(),
            )