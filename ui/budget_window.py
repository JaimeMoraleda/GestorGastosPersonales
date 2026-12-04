"""Ventana de presupuestos: seguimiento visual y gestión."""

import tkinter as tk
from tkinter import messagebox, ttk

from constants import EXPENSE
from services.budget_manager import (
    STATUS_EXCEEDED,
    STATUS_OK,
    STATUS_WARNING,
    copy_budgets,
    create_budget,
    edit_budget,
    find_budget,
    get_budget_status,
    get_budget_summary,
    remove_budget,
)
from services.categories import get_categories
from services.validators import (
    current_month,
    month_label,
    parse_amount,
    parse_month,
    shift_month,
)
from theme import colors, typography

BG = colors.BACKGROUND
COLORS = {
    STATUS_OK: colors.SUCCESS,
    STATUS_WARNING: colors.WARNING,
    STATUS_EXCEEDED: colors.DANGER,
}
STATUS_TEXT = {
    STATUS_OK: "En orden",
    STATUS_WARNING: "Cerca del límite",
    STATUS_EXCEEDED: "Excedido",
}


class BudgetWindow:

    def __init__(self, parent, on_change=None):

        self.parent = parent
        self.on_change = on_change
        self.selected_budget_id = None

        self.window = tk.Toplevel(parent)
        self.window.title("Presupuestos")
        self.window.geometry("920x680")
        self.window.minsize(800, 560)
        self.window.configure(bg=BG)
        self.window.transient(parent)

        self.month_var = tk.StringVar(value=current_month())

        self._build_header()
        self._build_tabs()

        self.refresh()

    # --------------------------------------------------
    # CABECERA: SELECTOR DE MES
    # --------------------------------------------------

    def _build_header(self):

        header = tk.Frame(self.window, bg=BG)
        header.pack(fill="x", padx=25, pady=(18, 8))

        tk.Label(
            header, text="Presupuestos",
            font=typography.TITLE_WINDOW, fg=colors.TEXT_TITLE, bg=BG
        ).pack(side="left")

        nav = tk.Frame(header, bg=BG)
        nav.pack(side="right")

        self._nav_button(nav, "◀", lambda: self.change_month(-1))

        self.month_entry = ttk.Entry(
            nav, textvariable=self.month_var, width=9, justify="center"
        )
        self.month_entry.pack(side="left", padx=4)
        self.month_entry.bind("<Return>", lambda event: self.refresh())

        self._nav_button(nav, "▶", lambda: self.change_month(1))
        self._nav_button(nav, "Hoy", self.go_to_today, width=5)

        self.month_title = tk.Label(
            self.window, text="", font=typography.BODY,
            fg=colors.TEXT_MUTED, bg=BG
        )
        self.month_title.pack(anchor="w", padx=27)

    def _nav_button(self, parent, text, command, width=3):

        tk.Button(
            parent, text=text, command=command, width=width,
            font=typography.SMALL_BOLD, bg=colors.BUTTON_NEUTRAL, fg=colors.TEXT,
            relief="flat", cursor="hand2"
        ).pack(side="left", padx=2)

    def get_month(self):
        """Mes del selector; si no es válido avisa y devuelve None."""

        try:
            return parse_month(self.month_var.get())
        except ValueError as error:
            messagebox.showerror("Mes no válido", str(error), parent=self.window)
            return None

    def change_month(self, delta):

        month = self.get_month()

        if month:
            self.month_var.set(shift_month(month, delta))
            self.clear_form()
            self.refresh()

    def go_to_today(self):

        self.month_var.set(current_month())
        self.clear_form()
        self.refresh()

    # --------------------------------------------------
    # PESTAÑAS
    # --------------------------------------------------

    def _build_tabs(self):

        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill="both", expand=True, padx=25, pady=(10, 20))

        self.tracking_tab = tk.Frame(self.notebook, bg=BG)
        self.manage_tab = tk.Frame(self.notebook, bg=BG)

        self.notebook.add(self.tracking_tab, text="  Seguimiento  ")
        self.notebook.add(self.manage_tab, text="  Gestionar  ")

        self._build_tracking_tab()
        self._build_manage_tab()

    # --------------------------------------------------
    # PESTAÑA SEGUIMIENTO
    # --------------------------------------------------

    def _build_tracking_tab(self):

        cards = tk.Frame(self.tracking_tab, bg=BG)
        cards.pack(fill="x", pady=(12, 8))

        self.total_budget_label = self._card(cards, "PRESUPUESTADO", colors.PRIMARY)
        self.total_spent_label = self._card(cards, "GASTADO", colors.DANGER)
        self.total_left_title, self.total_left_label = self._card(
            cards, "RESTANTE", colors.SUCCESS, return_title=True
        )

        self.alert_label = tk.Label(
            self.tracking_tab, text="", font=typography.LABEL_BOLD,
            bg=BG, anchor="w", justify="left", wraplength=800
        )
        self.alert_label.pack(fill="x", padx=6, pady=(0, 6))

        container = tk.Frame(self.tracking_tab, bg=colors.SURFACE)
        container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(container, bg=colors.SURFACE, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            container, orient="vertical", command=self.canvas.yview
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.rows_frame = tk.Frame(self.canvas, bg=colors.SURFACE)
        self.rows_window = self.canvas.create_window(
            (0, 0), window=self.rows_frame, anchor="nw"
        )

        self.rows_frame.bind(
            "<Configure>",
            lambda event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.rows_window, width=event.width
            )
        )

    def _card(self, parent, title, color, return_title=False):

        card = tk.Frame(
            parent, bg=colors.SURFACE,
            highlightbackground=colors.BORDER, highlightthickness=1
        )
        card.pack(side="left", fill="both", expand=True, padx=4)

        title_label = tk.Label(
            card, text=title, font=typography.SMALL_BOLD,
            fg=colors.TEXT_MUTED, bg=colors.SURFACE
        )
        title_label.pack(anchor="w", padx=14, pady=(10, 2))

        value = tk.Label(
            card, text="0.00 €", font=typography.HEADING,
            fg=color, bg=colors.SURFACE
        )
        value.pack(anchor="w", padx=14, pady=(0, 10))

        return (title_label, value) if return_title else value

    def _draw_progress_bar(self, parent, item):
        """Barra de progreso: relleno limitado al 100 %; si se excede,
        la barra entera se muestra en rojo."""

        width, height = 520, 16
        canvas = tk.Canvas(
            parent, width=width, height=height,
            bg=colors.PROGRESS_TRACK, highlightthickness=0
        )

        filled = min(item["percent"], 100) / 100 * width

        if filled > 0:
            canvas.create_rectangle(
                0, 0, filled, height,
                fill=COLORS[item["status"]], outline=""
            )

        # Marca del 80 % (umbral de aviso)
        canvas.create_line(
            width * 0.8, 0, width * 0.8, height, fill=colors.SURFACE
        )

        return canvas

    def _render_tracking(self, summary):

        for child in self.rows_frame.winfo_children():
            child.destroy()

        total = summary["total"]

        if total is None:
            self.total_budget_label.config(text="0.00 €")
            self.total_spent_label.config(text="0.00 €")
            self.total_left_title.config(text="RESTANTE")
            self.total_left_label.config(text="0.00 €", fg=colors.SUCCESS)
            self.alert_label.config(text="", fg=colors.TEXT)
        else:
            self.total_budget_label.config(text=f"{total['budget']:.2f} €")
            self.total_spent_label.config(text=f"{total['spent']:.2f} €")

            if total["excess"] > 0:
                self.total_left_title.config(text="EXCESO")
                self.total_left_label.config(
                    text=f"{total['excess']:.2f} €", fg=COLORS[STATUS_EXCEEDED]
                )
            else:
                self.total_left_title.config(text="RESTANTE")
                self.total_left_label.config(
                    text=f"{total['remaining']:.2f} €",
                    fg=COLORS[STATUS_OK]
                )

            exceeded = summary["exceeded"]

            if exceeded:
                names = ", ".join(item["category"] for item in exceeded)
                self.alert_label.config(
                    text=f"⚠ Presupuestos excedidos: {names}",
                    fg=COLORS[STATUS_EXCEEDED]
                )
            else:
                self.alert_label.config(
                    text="✔ Ningún presupuesto excedido este mes.",
                    fg=COLORS[STATUS_OK]
                )

        if not summary["items"]:
            tk.Label(
                self.rows_frame,
                text=(
                    "No hay presupuestos para este mes.\n"
                    "Créalos en la pestaña «Gestionar»."
                ),
                font=typography.BODY, fg=colors.TEXT_MUTED, bg=colors.SURFACE, pady=30
            ).pack(fill="x")

        for item in summary["items"]:
            self._render_budget_row(item)

        if summary["unbudgeted"]:
            tk.Label(
                self.rows_frame,
                text=(
                    f"Gastos sin presupuesto: {summary['unbudgeted_total']:.2f} €"
                ),
                font=typography.LABEL_BOLD, fg=colors.TEXT, bg=colors.SURFACE,
                anchor="w"
            ).pack(fill="x", padx=16, pady=(14, 2))

            detail = ", ".join(
                f"{name} ({amount:.2f} €)"
                for name, amount in summary["unbudgeted"]
            )
            tk.Label(
                self.rows_frame, text=detail, font=typography.SMALL,
                fg=colors.TEXT_MUTED, bg=colors.SURFACE, anchor="w",
                justify="left", wraplength=780
            ).pack(fill="x", padx=16, pady=(0, 12))

    def _render_budget_row(self, item):

        row = tk.Frame(self.rows_frame, bg=colors.SURFACE)
        row.pack(fill="x", padx=16, pady=(12, 0))

        top = tk.Frame(row, bg=colors.SURFACE)
        top.pack(fill="x")

        tk.Label(
            top, text=item["category"], font=typography.BODY_BOLD,
            fg=colors.TEXT_TITLE, bg=colors.SURFACE
        ).pack(side="left")

        tk.Label(
            top, text=STATUS_TEXT[item["status"]],
            font=typography.SMALL_BOLD,
            fg=COLORS[item["status"]], bg=colors.SURFACE
        ).pack(side="right")

        self._draw_progress_bar(row, item).pack(fill="x", pady=(4, 2))

        if item["status"] == STATUS_EXCEEDED:
            detail = (
                f"{item['spent']:.2f} € de {item['budget']:.2f} €  ·  "
                f"te has pasado {item['excess']:.2f} €  ({item['percent']:.0f}%)"
            )
        else:
            detail = (
                f"{item['spent']:.2f} € de {item['budget']:.2f} €  ·  "
                f"quedan {item['remaining']:.2f} €  ({item['percent']:.0f}%)"
            )

        tk.Label(
            row, text=detail, font=typography.SMALL, fg=colors.TEXT_MUTED,
            bg=colors.SURFACE, anchor="w"
        ).pack(fill="x")

    # --------------------------------------------------
    # PESTAÑA GESTIONAR
    # --------------------------------------------------

    def _build_manage_tab(self):

        form = tk.LabelFrame(
            self.manage_tab, text="Datos del presupuesto",
            font=typography.LABEL_BOLD, bg=BG, fg=colors.TEXT_TITLE,
            padx=15, pady=10
        )
        form.pack(fill="x", pady=(12, 10))

        tk.Label(form, text="Categoría", bg=BG,
                 font=typography.LABEL_BOLD).grid(row=0, column=0, sticky="w", padx=5)
        self.category_combo = ttk.Combobox(form, state="readonly", width=22)
        self.category_combo.grid(row=1, column=0, padx=5, pady=(4, 6), sticky="ew")

        tk.Label(form, text="Límite (€)", bg=BG,
                 font=typography.LABEL_BOLD).grid(row=0, column=1, sticky="w", padx=5)
        self.amount_entry = ttk.Entry(form, width=15)
        self.amount_entry.grid(row=1, column=1, padx=5, pady=(4, 6), sticky="ew")

        self.form_hint = tk.Label(
            form, text="Se creará para el mes seleccionado arriba.",
            font=typography.SMALL, fg=colors.TEXT_MUTED, bg=BG
        )
        self.form_hint.grid(row=2, column=0, columnspan=2, sticky="w", padx=5)

        form.columnconfigure(0, weight=2)
        form.columnconfigure(1, weight=1)

        buttons = tk.Frame(self.manage_tab, bg=BG)
        buttons.pack(fill="x", pady=(0, 10))

        self._action_button(buttons, "Guardar presupuesto", self.save_budget, colors.SUCCESS)
        self._action_button(buttons, "Eliminar seleccionado", self.delete_selected, colors.DANGER)
        self._action_button(buttons, "Limpiar", self.clear_form, colors.BUTTON_NEUTRAL, fg=colors.TEXT)
        self._action_button(
            buttons, "Copiar del mes anterior", self.copy_previous_month,
            colors.PRIMARY, side="right"
        )

        table_frame = tk.Frame(self.manage_tab, bg=colors.SURFACE)
        table_frame.pack(fill="both", expand=True)

        columns = ("category", "budget", "spent", "left", "status")
        self.table = ttk.Treeview(
            table_frame, columns=columns, show="headings", selectmode="browse"
        )

        headings = {
            "category": ("Categoría", 190, "w"),
            "budget": ("Presupuesto", 110, "e"),
            "spent": ("Gastado", 110, "e"),
            "left": ("Restante / exceso", 150, "e"),
            "status": ("Estado", 130, "center"),
        }

        for key, (text, width, anchor) in headings.items():
            self.table.heading(key, text=text)
            self.table.column(key, width=width, anchor=anchor)

        self.table.tag_configure("ok", foreground=COLORS[STATUS_OK])
        self.table.tag_configure("warning", foreground=COLORS[STATUS_WARNING])
        self.table.tag_configure("exceeded", foreground=COLORS[STATUS_EXCEEDED])

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.table.yview
        )
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=8)

        self.table.bind("<<TreeviewSelect>>", self.select_budget)

    def _action_button(self, parent, text, command, bg, fg=colors.TEXT_ON_ACCENT, side="left"):

        tk.Button(
            parent, text=text, command=command,
            font=typography.LABEL_BOLD, bg=bg, fg=fg,
            relief="flat", padx=14, pady=8, cursor="hand2"
        ).pack(side=side, padx=(0, 8) if side == "left" else (8, 0))

    # --------------------------------------------------
    # DATOS
    # --------------------------------------------------

    def refresh(self):
        """Recarga seguimiento, tabla y categorías del mes seleccionado."""

        month = self.get_month()

        if not month:
            return

        self.month_var.set(month)
        self.month_title.config(text=month_label(month).capitalize())

        try:
            self.category_combo["values"] = get_categories(EXPENSE)

            summary = get_budget_summary(month)

            self._render_tracking(summary)

            for item in self.table.get_children():
                self.table.delete(item)

            for item in summary["items"]:
                if item["status"] == STATUS_EXCEEDED:
                    left = f"-{item['excess']:.2f} €"
                else:
                    left = f"{item['remaining']:.2f} €"

                self.table.insert(
                    "", "end", iid=str(item["id"]),
                    values=(
                        item["category"],
                        f"{item['budget']:.2f} €",
                        f"{item['spent']:.2f} €",
                        left,
                        STATUS_TEXT[item["status"]],
                    ),
                    tags=(item["status"],)
                )

            if self.selected_budget_id is not None and not self.table.exists(
                str(self.selected_budget_id)
            ):
                self.clear_form()

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se han podido cargar los presupuestos:\n{error}",
                parent=self.window
            )

    def clear_form(self):

        self.selected_budget_id = None
        self.category_combo.set("")
        self.amount_entry.delete(0, tk.END)
        self.form_hint.config(text="Se creará para el mes seleccionado arriba.")

        for item in self.table.selection():
            self.table.selection_remove(item)

    def select_budget(self, event=None):

        selected = self.table.selection()

        if not selected:
            return

        # Se lee de la base de datos (no de la tabla) para no perder
        # información: Tkinter convierte en número los textos como "2024".
        budget = find_budget(int(selected[0]))

        if budget is None:
            self.refresh()
            return

        self.selected_budget_id = budget[0]
        self.category_combo.set(budget[1])
        self.amount_entry.delete(0, tk.END)
        self.amount_entry.insert(0, f"{budget[3]:.2f}")
        self.form_hint.config(
            text=f"Editando el presupuesto de {budget[1]} de {month_label(budget[2])}."
        )

    # --------------------------------------------------
    # ACCIONES
    # --------------------------------------------------

    def _changed(self):
        if self.on_change:
            self.on_change()

    def save_budget(self):

        month = self.get_month()

        if not month:
            return

        try:
            category = self.category_combo.get().strip()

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
            messagebox.showerror("Datos no válidos", str(error), parent=self.window)
            return

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido guardar el presupuesto:\n{error}",
                parent=self.window
            )
            return

        self.clear_form()
        self.refresh()
        self._changed()

        messagebox.showinfo("Presupuesto guardado", message, parent=self.window)

    def delete_selected(self):

        selected = self.table.selection()

        if not selected:
            messagebox.showwarning(
                "Ningún presupuesto seleccionado",
                "Selecciona un presupuesto de la tabla.",
                parent=self.window
            )
            return

        if not messagebox.askyesno(
            "Confirmar eliminación",
            "¿Quieres eliminar el presupuesto seleccionado?",
            parent=self.window
        ):
            return

        try:
            remove_budget(int(selected[0]))

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido eliminar el presupuesto:\n{error}",
                parent=self.window
            )
            self.refresh()
            return

        self.clear_form()
        self.refresh()
        self._changed()

    def copy_previous_month(self):

        month = self.get_month()

        if not month:
            return

        previous = shift_month(month, -1)

        try:
            created = copy_budgets(previous, month)

        except Exception as error:
            messagebox.showerror("Error", str(error), parent=self.window)
            return

        self.refresh()
        self._changed()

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

        messagebox.showinfo("Copiar presupuestos", text, parent=self.window)
