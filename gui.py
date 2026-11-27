
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from constants import EXPENSE, INCOME
from database.db import (
    get_transactions,
    get_transaction,
    delete_transaction
)

from services.budget_manager import (
    STATUS_EXCEEDED,
    check_budget_alert,
    describe_status
)
from services.categories import get_categories
from services.expense_manager import register_transaction, edit_transaction
from services.transaction_filters import filter_transactions

from visualization.charts import show_charts_window
from ui.budget_window import BudgetWindow
from ui.filters_panel import FiltersPanel
from ui.statistics_window import StatisticsWindow


class ExpenseTrackerApp:

    def __init__(self, root):

        self.root = root
        self.root.title("Gestor de Gastos Personales")
        self.root.geometry("1100x700")
        self.root.minsize(850, 550)
        self.root.configure(bg="#F3F5F9")

        self.current_filters = None
        self.budget_window = None

        self.setup_styles()
        self.create_widgets()
        self.refresh_data()

    # --------------------------------------------------
    # ESTILOS
    # --------------------------------------------------

    def setup_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background="white",
            foreground="#263238",
            rowheight=35,
            fieldbackground="white",
            font=("Segoe UI", 10)
        )

        style.configure(
            "Treeview.Heading",
            background="#E8EDF5",
            foreground="#263238",
            font=("Segoe UI", 10, "bold"),
            padding=10
        )

        style.map(
            "Treeview",
            background=[("selected", "#D6E4FF")],
            foreground=[("selected", "#172B4D")]
        )

    # --------------------------------------------------
    # CREAR INTERFAZ PRINCIPAL
    # --------------------------------------------------

    def create_widgets(self):

        header = tk.Frame(
            self.root,
            bg="#172B4D",
            height=110
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Gestor de Gastos Personales",
            font=("Segoe UI", 22, "bold"),
            fg="white",
            bg="#172B4D"
        ).pack(anchor="w", padx=30, pady=(20, 0))

        tk.Label(
            header,
            text="Controla tus ingresos, gastos y ahorro",
            font=("Segoe UI", 11),
            fg="#C5D3E8",
            bg="#172B4D"
        ).pack(anchor="w", padx=32)

        main_frame = tk.Frame(
            self.root,
            bg="#F3F5F9",
            padx=25,
            pady=20
        )

        main_frame.pack(fill="both", expand=True)

        self.summary_title = tk.Label(
            main_frame,
            text="Resumen financiero",
            font=("Segoe UI", 17, "bold"),
            fg="#172B4D",
            bg="#F3F5F9"
        )
        self.summary_title.pack(anchor="w", pady=(0, 12))

        # Tarjetas financieras

        cards_frame = tk.Frame(
            main_frame,
            bg="#F3F5F9"
        )
        cards_frame.pack(fill="x", pady=(0, 18))

        self.income_label = self.create_card(
            cards_frame, "INGRESOS", "#16865B"
        )

        self.expense_label = self.create_card(
            cards_frame, "GASTOS", "#D94B4B"
        )

        self.balance_label = self.create_card(
            cards_frame, "AHORRO", "#315DA8"
        )

        # Botones principales (dos filas: movimientos y análisis)

        actions_frame = tk.Frame(main_frame, bg="#F3F5F9")
        actions_frame.pack(fill="x", pady=(0, 18))

        movements_row = tk.Frame(actions_frame, bg="#F3F5F9")
        movements_row.pack(fill="x", pady=(0, 8))

        analysis_row = tk.Frame(actions_frame, bg="#F3F5F9")
        analysis_row.pack(fill="x")

        self.create_action_button(
            movements_row, "+ Añadir ingreso",
            lambda: self.open_transaction_window(INCOME), "#16865B"
        )
        self.create_action_button(
            movements_row, "+ Añadir gasto",
            lambda: self.open_transaction_window(EXPENSE), "#D94B4B"
        )
        self.create_action_button(
            movements_row, "Editar movimiento",
            self.edit_selected_transaction, "#E09B32"
        )
        self.create_action_button(
            movements_row, "Eliminar movimiento",
            self.delete_selected_transaction, "#D94B4B"
        )

        self.create_action_button(
            analysis_row, "Presupuestos",
            self.open_budget_window, "#16865B"
        )
        self.create_action_button(
            analysis_row, "Estadísticas",
            self.open_statistics_window, "#315DA8"
        )
        self.create_action_button(
            analysis_row, "Ver gráficos",
            lambda: show_charts_window(self.root), "#315DA8"
        )

        # Panel de búsqueda y filtros

        self.filters_panel = FiltersPanel(
            main_frame,
            self.apply_filters,
            self.clear_filters
        )

        self.filters_panel.frame.pack(
            fill="x",
            pady=(0, 18)
        )

        # Tabla de movimientos

        tk.Label(
            main_frame,
            text="Últimos movimientos",
            font=("Segoe UI", 17, "bold"),
            fg="#172B4D",
            bg="#F3F5F9"
        ).pack(anchor="w", pady=(0, 12))

        table_frame = tk.Frame(
            main_frame,
            bg="white"
        )
        table_frame.pack(fill="both", expand=True)

        columns = (
            "id",
            "date",
            "type",
            "category",
            "description",
            "amount"
        )

        self.transaction_table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        self.transaction_table.heading("id", text="ID")
        self.transaction_table.heading("date", text="Fecha")
        self.transaction_table.heading("type", text="Tipo")
        self.transaction_table.heading("category", text="Categoría")
        self.transaction_table.heading("description", text="Descripción")
        self.transaction_table.heading("amount", text="Importe")

        self.transaction_table.column("id", width=50, anchor="center")
        self.transaction_table.column("date", width=110, anchor="center")
        self.transaction_table.column("type", width=100, anchor="center")
        self.transaction_table.column("category", width=140)
        self.transaction_table.column("description", width=250)
        self.transaction_table.column("amount", width=110, anchor="e")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.transaction_table.yview
        )

        self.transaction_table.configure(
            yscrollcommand=scrollbar.set
        )

        self.transaction_table.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        # Botones inferiores

        buttons_frame = tk.Frame(
            main_frame,
            bg="#F3F5F9"
        )
        buttons_frame.pack(fill="x", pady=(15, 0))

        tk.Button(
            buttons_frame,
            text="Actualizar datos",
            command=self.refresh_data,
            font=("Segoe UI", 10, "bold"),
            bg="#315DA8",
            fg="white",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2"
        ).pack(side="left")

        tk.Button(
            buttons_frame,
            text="Salir",
            command=self.root.destroy,
            font=("Segoe UI", 10, "bold"),
            bg="#E3E8F0",
            fg="#263238",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2"
        ).pack(side="right")

    def create_action_button(self, parent, text, command, color):

        tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 10, "bold"),
            bg=color,
            fg="white",
            relief="flat",
            padx=16,
            pady=11,
            cursor="hand2"
        ).pack(side="left", padx=(0, 8))

    # --------------------------------------------------
    # TARJETAS FINANCIERAS
    # --------------------------------------------------

    def create_card(self, parent, title, color):

        card = tk.Frame(
            parent,
            bg="white",
            highlightbackground="#E0E5ED",
            highlightthickness=1
        )

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=5
        )

        tk.Label(
            card,
            text=title,
            font=("Segoe UI", 10, "bold"),
            fg="#68778D",
            bg="white"
        ).pack(anchor="w", padx=18, pady=(15, 5))

        value_label = tk.Label(
            card,
            text="0.00 €",
            font=("Segoe UI", 20, "bold"),
            fg=color,
            bg="white"
        )

        value_label.pack(anchor="w", padx=18, pady=(0, 15))

        return value_label

    # --------------------------------------------------
    # AÑADIR INGRESOS Y GASTOS
    # --------------------------------------------------

    def open_transaction_window(self, transaction_type):

        window = tk.Toplevel(self.root)

        window.title(
            "Añadir ingreso"
            if transaction_type == "income"
            else "Añadir gasto"
        )

        window.geometry("430x430")
        window.resizable(False, False)
        window.configure(bg="#F3F5F9")
        window.transient(self.root)
        window.grab_set()

        title = (
            "Nuevo ingreso"
            if transaction_type == "income"
            else "Nuevo gasto"
        )

        color = (
            "#16865B"
            if transaction_type == "income"
            else "#D94B4B"
        )

        tk.Label(
            window,
            text=title,
            font=("Segoe UI", 19, "bold"),
            fg=color,
            bg="#F3F5F9"
        ).pack(pady=(20, 15))

        form_frame = tk.Frame(window, bg="#F3F5F9")
        form_frame.pack(fill="both", padx=35)

        tk.Label(
            form_frame,
            text="Importe (€)",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        amount_entry = ttk.Entry(form_frame, font=("Segoe UI", 11))
        amount_entry.pack(fill="x", pady=(5, 12))

        tk.Label(
            form_frame,
            text="Categoría",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        categories = get_categories(transaction_type)

        category_combo = ttk.Combobox(
            form_frame,
            values=categories,
            state="normal",
            font=("Segoe UI", 11)
        )
        category_combo.pack(fill="x", pady=(5, 12))

        tk.Label(
            form_frame,
            text="Descripción",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        description_entry = ttk.Entry(form_frame, font=("Segoe UI", 11))
        description_entry.pack(fill="x", pady=(5, 12))

        tk.Label(
            form_frame,
            text="Fecha (AAAA-MM-DD)",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        date_entry = ttk.Entry(form_frame, font=("Segoe UI", 11))
        date_entry.insert(0, date.today().isoformat())
        date_entry.pack(fill="x", pady=(5, 15))

        def save_transaction():

            try:
                transaction_date = date_entry.get().strip()
                category = category_combo.get().strip()

                register_transaction(
                    transaction_type,
                    category,
                    description_entry.get().strip(),
                    amount_entry.get(),
                    transaction_date
                )

            except ValueError as error:
                messagebox.showerror(
                    "Datos no válidos",
                    str(error),
                    parent=window
                )
                return

            except Exception as error:
                messagebox.showerror(
                    "Error",
                    f"No se ha podido guardar el movimiento:\n{error}",
                    parent=window
                )
                return

            self.refresh_data()

            message = "El movimiento se ha registrado correctamente."

            # Aviso si el gasto afecta a un presupuesto
            if transaction_type == EXPENSE:
                try:
                    alert = check_budget_alert(category, transaction_date)
                except Exception:
                    alert = None

                if alert:
                    message += "\n\nPresupuesto: " + describe_status(alert)

                    if alert["status"] == STATUS_EXCEEDED:
                        messagebox.showwarning(
                            "Presupuesto superado",
                            message,
                            parent=window
                        )
                        window.destroy()
                        return

            messagebox.showinfo(
                "Movimiento guardado",
                message,
                parent=window
            )

            window.destroy()

        tk.Button(
            window,
            text="Guardar movimiento",
            command=save_transaction,
            font=("Segoe UI", 11, "bold"),
            bg=color,
            fg="white",
            relief="flat",
            padx=25,
            pady=11,
            cursor="hand2"
        ).pack(pady=10)

        amount_entry.focus()

    # --------------------------------------------------
    # ACTUALIZAR TABLA Y RESUMEN
    # --------------------------------------------------

    def refresh_data(self):

        try:

            if self.current_filters is None:
                transactions = get_transactions()
            else:
                transactions = filter_transactions(
                    **self.current_filters
                )

            self.filters_panel.refresh_categories()

            if self.budget_window_is_open():
                self.budget_window.refresh()

            total_income = 0
            total_expenses = 0

            for item in self.transaction_table.get_children():
                self.transaction_table.delete(item)

            for transaction in transactions:

                transaction_id = transaction[0]
                transaction_date = transaction[1]
                transaction_type = transaction[2]
                category = transaction[3]
                description = transaction[4] or ""
                amount = transaction[5]

                if transaction_type == "income":
                    total_income += amount
                    displayed_type = "Ingreso"
                else:
                    total_expenses += amount
                    displayed_type = "Gasto"

                self.transaction_table.insert(
                    "",
                    "end",
                    iid=str(transaction_id),
                    values=(
                        transaction_id,
                        transaction_date,
                        displayed_type,
                        category,
                        description,
                        f"{amount:.2f} €"
                    )
                )

            balance = round(total_income - total_expenses, 2)
            total_income = round(total_income, 2)
            total_expenses = round(total_expenses, 2)

            self.summary_title.config(
                text=(
                    "Resumen financiero"
                    if self.current_filters is None
                    else "Resumen financiero (movimientos filtrados)"
                )
            )

            self.income_label.config(
                text=f"{total_income:.2f} €"
            )

            self.expense_label.config(
                text=f"{total_expenses:.2f} €"
            )

            self.balance_label.config(
                text=f"{balance:.2f} €"
            )

            return True

        except Exception as error:

            messagebox.showerror(
                "Error",
                f"No se han podido cargar los datos:\n{error}",
                parent=self.root
            )

            return False

    # --------------------------------------------------
    # FILTROS
    # --------------------------------------------------

    def apply_filters(self, filters):

        previous_filters = self.current_filters
        self.current_filters = filters

        # Si los filtros no son válidos se conservan los anteriores;
        # de lo contrario cada actualización posterior volvería a fallar.
        if not self.refresh_data():
            self.current_filters = previous_filters

    def clear_filters(self):

        self.current_filters = None
        self.refresh_data()

    # --------------------------------------------------
    # ELIMINAR MOVIMIENTOS
    # --------------------------------------------------

    def delete_selected_transaction(self):

        selected_items = self.transaction_table.selection()

        if not selected_items:
            messagebox.showwarning(
                "Ningún movimiento seleccionado",
                "Selecciona un movimiento de la tabla antes de eliminarlo.",
                parent=self.root
            )
            return

        selected_item = selected_items[0]

        transaction_id = int(selected_item)

        confirmation = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Estás seguro de que quieres eliminar el movimiento con ID {transaction_id}?",
            parent=self.root
        )

        if not confirmation:
            return

        try:

            delete_transaction(transaction_id)

            updated = self.refresh_data()

            if updated:
                messagebox.showinfo(
                    "Movimiento eliminado",
                    "El movimiento se ha eliminado correctamente.",
                    parent=self.root
                )

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido eliminar el movimiento:\n{error}",
                parent=self.root
            )

    # --------------------------------------------------
    # EDITAR MOVIMIENTOS
    # --------------------------------------------------

    def edit_selected_transaction(self):

        selected_items = self.transaction_table.selection()

        if not selected_items:
            messagebox.showwarning(
                "Ningún movimiento seleccionado",
                "Selecciona un movimiento de la tabla antes de editarlo.",
                parent=self.root
            )
            return

        selected_item = selected_items[0]

        transaction_id = int(selected_item)

        transaction = get_transaction(transaction_id)

        if transaction is None:
            messagebox.showerror(
                "Error",
                "No se ha encontrado el movimiento seleccionado.",
                parent=self.root
            )
            self.refresh_data()
            return

        transaction_date = transaction[1]
        transaction_type = transaction[2]
        category = transaction[3]
        description = transaction[4] or ""
        amount = transaction[5]

        window = tk.Toplevel(self.root)

        window.title("Editar movimiento")
        window.geometry("430x480")
        window.resizable(False, False)
        window.configure(bg="#F3F5F9")
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text=f"Editar movimiento #{transaction_id}",
            font=("Segoe UI", 17, "bold"),
            fg="#172B4D",
            bg="#F3F5F9"
        ).pack(pady=(20, 15))

        form_frame = tk.Frame(window, bg="#F3F5F9")
        form_frame.pack(fill="both", padx=35)

        tk.Label(
            form_frame,
            text="Tipo de movimiento",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        type_combo = ttk.Combobox(
            form_frame,
            values=["Ingreso", "Gasto"],
            state="readonly",
            font=("Segoe UI", 11)
        )

        type_combo.set(
            "Ingreso" if transaction_type == "income" else "Gasto"
        )
        type_combo.pack(fill="x", pady=(5, 12))

        tk.Label(
            form_frame,
            text="Importe (€)",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        amount_entry = ttk.Entry(form_frame, font=("Segoe UI", 11))
        amount_entry.insert(0, str(amount))
        amount_entry.pack(fill="x", pady=(5, 12))

        tk.Label(
            form_frame,
            text="Categoría",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        category_entry = ttk.Combobox(
            form_frame,
            values=get_categories(transaction_type),
            state="normal",
            font=("Segoe UI", 11)
        )
        category_entry.set(category)
        category_entry.pack(fill="x", pady=(5, 12))

        def update_category_choices(event=None):
            new_type = (
                INCOME if type_combo.get() == "Ingreso" else EXPENSE
            )
            category_entry["values"] = get_categories(new_type)

        type_combo.bind("<<ComboboxSelected>>", update_category_choices)

        tk.Label(
            form_frame,
            text="Descripción",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        description_entry = ttk.Entry(form_frame, font=("Segoe UI", 11))
        description_entry.insert(0, description)
        description_entry.pack(fill="x", pady=(5, 12))

        tk.Label(
            form_frame,
            text="Fecha (AAAA-MM-DD)",
            font=("Segoe UI", 10, "bold"),
            bg="#F3F5F9"
        ).pack(anchor="w")

        date_entry = ttk.Entry(form_frame, font=("Segoe UI", 11))
        date_entry.insert(0, transaction_date)
        date_entry.pack(fill="x", pady=(5, 15))

        def save_changes():

            try:
                edit_transaction(
                    transaction_id,
                    "income" if type_combo.get() == "Ingreso" else "expense",
                    category_entry.get().strip(),
                    description_entry.get().strip(),
                    amount_entry.get(),
                    date_entry.get().strip()
                )

            except ValueError as error:
                messagebox.showerror(
                    "Datos no válidos",
                    str(error),
                    parent=window
                )
                return

            except Exception as error:
                messagebox.showerror(
                    "Error",
                    f"No se ha podido editar el movimiento:\n{error}",
                    parent=window
                )
                return

            updated = self.refresh_data()

            if updated:
                messagebox.showinfo(
                    "Movimiento actualizado",
                    "Los cambios se han guardado correctamente.",
                    parent=window
                )
                window.destroy()

        tk.Button(
            window,
            text="Guardar cambios",
            command=save_changes,
            font=("Segoe UI", 11, "bold"),
            bg="#315DA8",
            fg="white",
            relief="flat",
            padx=25,
            pady=11,
            cursor="hand2"
        ).pack(pady=10)

    # --------------------------------------------------
    # PRESUPUESTOS Y ESTADÍSTICAS
    # --------------------------------------------------

    def budget_window_is_open(self):

        return (
            self.budget_window is not None
            and self.budget_window.window.winfo_exists()
        )

    def open_budget_window(self):

        if self.budget_window_is_open():
            self.budget_window.window.lift()
            self.budget_window.refresh()
            return

        self.budget_window = BudgetWindow(self.root)

    def open_statistics_window(self):

        StatisticsWindow(self.root)
