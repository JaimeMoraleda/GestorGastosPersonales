"""Pantalla de presupuestos: seguimiento visual y gestión."""

from tkinter import messagebox, ttk

import customtkinter as ctk

from constants import EXPENSE
from services.budget_manager import (
    copy_budgets,
    create_budget,
    edit_budget,
    find_budget,
    get_budget_summary,
    remove_budget,
)
from services.categories import get_categories
from services.category_colors import get_color_maps, stored_color
from services.validators import (
    current_month,
    month_label,
    parse_amount,
    shift_month,
)
from theme import typography
from theme.category_colors import category_color, category_color_pair
from ui.components.color_dots import DotImages
from ui.components.empty_state import EmptyState
from ui.components.logic import budget_detail, status_text
from ui.components.month_selector import MonthSelector
from ui.components.progress_bar import BudgetProgress
from ui.components.style import font, pair
from ui.components.summary_card import SummaryCard
from ui.components.table_style import apply_table_style, configure_status_tags
from ui.view_logic import remaining_card, remaining_text, summary_alert

HINT_NEW = "Se creará para el mes seleccionado arriba."


class BudgetsView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.frame = self
        self.selected_budget_id = None
        self._color_map = {}
        self._dots = DotImages()

        apply_table_style()

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        header = ctk.CTkFrame(inner, fg_color="transparent")
        header.pack(fill="x")

        ctk.CTkLabel(
            header, text="Presupuestos", anchor="w",
            font=font(typography.TITLE_WINDOW),
            text_color=pair("TEXT_TITLE"),
        ).pack(side="left")

        self.month_selector = MonthSelector(
            header, month=current_month(), on_change=self._on_month_changed
        )
        self.month_selector.pack(side="right")

        self._month_title = ctk.CTkLabel(
            inner, text="", anchor="w",
            font=font(typography.BODY), text_color=pair("TEXT_MUTED"),
        )
        self._month_title.pack(anchor="w", pady=(0, 10))

        self.tabs = ctk.CTkTabview(inner, fg_color=pair("SURFACE"))
        self.tabs.pack(fill="both", expand=True)
        self.tabs.add("Seguimiento")
        self.tabs.add("Gestionar")

        self._build_tracking(self.tabs.tab("Seguimiento"))
        self._build_manage(self.tabs.tab("Gestionar"))

    # ------------------------------------------------------------ seguimiento
    def _build_tracking(self, tab):

        cards = ctk.CTkFrame(tab, fg_color="transparent")
        cards.pack(fill="x", pady=(4, 8))
        cards.grid_columnconfigure((0, 1, 2), weight=1, uniform="cards")

        self._budget_card = SummaryCard(cards, "PRESUPUESTADO", "PRIMARY")
        self._spent_card = SummaryCard(cards, "GASTADO", "DANGER")
        self._left_card = SummaryCard(cards, "RESTANTE", "SUCCESS")

        for column, card in enumerate(
            (self._budget_card, self._spent_card, self._left_card)
        ):
            card.grid(row=0, column=column, sticky="nsew", padx=5)

        self._alert = ctk.CTkLabel(
            tab, text="", anchor="w", justify="left", wraplength=800,
            font=font(typography.LABEL_BOLD), text_color=pair("TEXT"),
        )
        self._alert.pack(fill="x", padx=6, pady=(0, 6))

        self._rows = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self._rows.pack(fill="both", expand=True)

    def _render_tracking(self, summary):

        total = summary["total"]

        self._budget_card.set_amount(total["budget"] if total else 0.0)
        self._spent_card.set_amount(total["spent"] if total else 0.0)

        title, amount, accent = remaining_card(total)
        self._left_card.set_title(title)
        self._left_card.set_amount(amount, accent)

        text, color = summary_alert(summary)
        self._alert.configure(text=text, text_color=pair(color))

        for child in self._rows.winfo_children():
            child.destroy()

        if not summary["items"]:
            EmptyState(
                self._rows,
                "No hay presupuestos para este mes",
                "Créalos en la pestaña «Gestionar» o copia los del mes anterior.",
                action_text="Ir a Gestionar",
                action=lambda: self.tabs.set("Gestionar"),
            ).pack(fill="x")

        for item in summary["items"]:
            bar = BudgetProgress(
                self._rows, item["category"],
                marker=category_color_pair(
                    item["category"], stored_color(self._color_map, item["category"])
                ),
            )


            bar.pack(fill="x", padx=8, pady=(10, 2))
            bar.update_progress(
                item["percent"], item["status"], detail=budget_detail(item)
            )

        if summary["unbudgeted"]:
            ctk.CTkLabel(
                self._rows, anchor="w",
                text=f"Gastos sin presupuesto: {summary['unbudgeted_total']:.2f} €",
                font=font(typography.LABEL_BOLD), text_color=pair("TEXT"),
            ).pack(fill="x", padx=8, pady=(16, 2))

            ctk.CTkLabel(
                self._rows, anchor="w", justify="left", wraplength=760,
                text=", ".join(
                    f"{name} ({amount:.2f} €)"
                    for name, amount in summary["unbudgeted"]
                ),
                font=font(typography.SMALL), text_color=pair("TEXT_MUTED"),
            ).pack(fill="x", padx=8, pady=(0, 10))

    # --------------------------------------------------------------- gestión
    def _build_manage(self, tab):

        form = ctk.CTkFrame(tab, fg_color="transparent")
        form.pack(fill="x", pady=(6, 4))
        form.grid_columnconfigure(0, weight=2)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            form, text="Categoría", anchor="w",
            font=font(typography.LABEL_BOLD), text_color=pair("TEXT"),
        ).grid(row=0, column=0, sticky="w", padx=5)

        ctk.CTkLabel(
            form, text="Límite (€)", anchor="w",
            font=font(typography.LABEL_BOLD), text_color=pair("TEXT"),
        ).grid(row=0, column=1, sticky="w", padx=5)

        self.category_box = ctk.CTkComboBox(form, values=[""], state="readonly")
        self.category_box.grid(row=1, column=0, sticky="ew", padx=5, pady=(4, 6))
        self.category_box.set("")

        self.amount_entry = ctk.CTkEntry(form, placeholder_text="0,00")
        self.amount_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=(4, 6))

        self._hint = ctk.CTkLabel(
            form, text=HINT_NEW, anchor="w",
            font=font(typography.SMALL), text_color=pair("TEXT_MUTED"),
        )
        self._hint.grid(row=2, column=0, columnspan=2, sticky="w", padx=5)

        buttons = ctk.CTkFrame(tab, fg_color="transparent")
        buttons.pack(fill="x", pady=(4, 8))

        self._action(buttons, "Guardar presupuesto", self.save_budget, "SUCCESS")
        self._action(buttons, "Eliminar seleccionado", self.delete_selected, "DANGER")
        self._action(
            buttons, "Limpiar", self.clear_form, "BUTTON_NEUTRAL", text_color="TEXT"
        )
        self._action(
            buttons, "Copiar del mes anterior", self.copy_previous_month,
            "PRIMARY", side="right",
        )

        table_box = ctk.CTkFrame(tab, fg_color="transparent")
        table_box.pack(fill="both", expand=True)

        columns = ("budget", "spent", "left", "status")
        self.table = ttk.Treeview(
            table_box, columns=columns, show="tree headings", selectmode="browse"
        )

        # La categoría va en la primera columna (#0) para mostrar su punto de color
        self.table.heading("#0", text="Categoría")
        self.table.column("#0", width=190, anchor="w", stretch=False)

        for key, title, width, anchor in (
            ("budget", "Presupuesto", 110, "e"),
            ("spent", "Gastado", 110, "e"),
            ("left", "Restante / exceso", 150, "e"),
            ("status", "Estado", 130, "center"),
        ):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor=anchor)

        configure_status_tags(self.table)

        scrollbar = ttk.Scrollbar(
            table_box, orient="vertical", command=self.table.yview
        )
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.table.bind("<<TreeviewSelect>>", self.select_budget)

    @staticmethod
    def _action(parent, text, command, color, text_color="TEXT_ON_ACCENT", side="left"):
        ctk.CTkButton(
            parent, text=text, command=command, height=34,
            fg_color=pair(color), text_color=pair(text_color),
        ).pack(side=side, padx=(0, 8) if side == "left" else (8, 0))

    # ----------------------------------------------------------------- datos
    def _parent_window(self):
        return self.winfo_toplevel()

    def _on_month_changed(self, month=None):
        self.clear_form()
        self.refresh()

    def apply_theme(self):
        """Reaplica los colores de la tabla tras cambiar de tema."""
        configure_status_tags(self.table)

    def refresh(self):
        """Recarga seguimiento, tabla y categorías del mes seleccionado."""

        month = self.month_selector.get_month()

        self._month_title.configure(text=month_label(month).capitalize())

        try:
            self.category_box.configure(values=get_categories(EXPENSE))

            summary = get_budget_summary(month)
            self._color_map = get_color_maps()["expense"]

            self._render_tracking(summary)

            for row in self.table.get_children():
                self.table.delete(row)

            for item in summary["items"]:
                dot = self._dots.get(category_color(
                    item["category"], stored_color(self._color_map, item["category"])
                ))

                self.table.insert(
                    "", "end", iid=str(item["id"]),
                    text=item["category"], image=dot,
                    values=(
                        f"{item['budget']:.2f} €",
                        f"{item['spent']:.2f} €",
                        remaining_text(item),
                        status_text(item["status"]),
                    ),
                    tags=(item["status"],),
                )

            if (
                self.selected_budget_id is not None
                and not self.table.exists(str(self.selected_budget_id))
            ):
                self.clear_form()

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se han podido cargar los presupuestos:\n{error}",
                parent=self._parent_window(),
            )

    def clear_form(self):

        self.selected_budget_id = None
        self.category_box.set("")
        self.amount_entry.delete(0, "end")
        self._hint.configure(text=HINT_NEW)

        for item in self.table.selection():
            self.table.selection_remove(item)

    def select_budget(self, event=None):

        selected = self.table.selection()

        if not selected:
            return

        # Se lee de la base de datos (no de la tabla): Tkinter convierte en
        # número los textos como "2024" y se perdería la categoría original.
        budget = find_budget(int(selected[0]))

        if budget is None:
            self.refresh()
            return

        self.selected_budget_id = budget[0]
        self.category_box.set(budget[1])
        self.amount_entry.delete(0, "end")
        self.amount_entry.insert(0, f"{budget[3]:.2f}")
        self._hint.configure(
            text=f"Editando el presupuesto de {budget[1]} de {month_label(budget[2])}."
        )

    # --------------------------------------------------------------- acciones
    def save_budget(self):

        month = self.month_selector.get_month()
        window = self._parent_window()

        try:
            category = self.category_box.get().strip()

            if not category:
                raise ValueError("Debes seleccionar una categoría de gastos.")

            amount = parse_amount(self.amount_entry.get(), "El presupuesto")

            if self.selected_budget_id is None:
                create_budget(category, month, amount)
                message = "El presupuesto se ha creado correctamente."
            else:
                edit_budget(self.selected_budget_id, category, month, amount)
                message = "El presupuesto se ha actualizado correctamente."

        except ValueError as error:
            messagebox.showerror("Datos no válidos", str(error), parent=window)
            return

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido guardar el presupuesto:\n{error}",
                parent=window,
            )
            return

        self.clear_form()
        self.refresh()

        messagebox.showinfo("Presupuesto guardado", message, parent=window)

    def delete_selected(self):

        window = self._parent_window()
        selected = self.table.selection()

        if not selected:
            messagebox.showwarning(
                "Ningún presupuesto seleccionado",
                "Selecciona un presupuesto de la tabla.",
                parent=window,
            )
            return

        if not messagebox.askyesno(
            "Confirmar eliminación",
            "¿Quieres eliminar el presupuesto seleccionado?",
            parent=window,
        ):
            return

        try:
            remove_budget(int(selected[0]))

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido eliminar el presupuesto:\n{error}",
                parent=window,
            )
            self.refresh()
            return

        self.clear_form()
        self.refresh()

    def copy_previous_month(self):

        month = self.month_selector.get_month()
        window = self._parent_window()

        try:
            previous = shift_month(month, -1)
            created = copy_budgets(previous, month)

        except Exception as error:
            messagebox.showerror("Error", str(error), parent=window)
            return

        self.refresh()

        if created:
            text = (
                f"Se han copiado {created} presupuesto(s) de "
                f"{month_label(previous)}."
            )
        else:
            text = (
                f"No había presupuestos nuevos que copiar de "
                f"{month_label(previous)}."
            )

        messagebox.showinfo("Copiar presupuestos", text, parent=window)