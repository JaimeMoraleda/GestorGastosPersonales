"""Diálogo para añadir o editar un movimiento."""

import tkinter as tk
from datetime import date
from tkinter import messagebox

import customtkinter as ctk

from services.budget_manager import check_budget_alert
from services.categories import get_categories
from services.expense_manager import edit_transaction, register_transaction
from theme import typography
from ui.components.style import font, pair
from ui.view_logic import save_message

TYPE_BY_LABEL = {"Ingreso": "income", "Gasto": "expense"}
LABEL_BY_TYPE = {"income": "Ingreso", "expense": "Gasto"}


class TransactionDialog(ctk.CTkToplevel):
    """Formulario modal.

    Para un movimiento nuevo se indica `transaction_type`. Para editar se
    pasa `transaction` (la fila de la base de datos). Tras guardar se llama
    a `on_saved()`.
    """

    def __init__(self, parent, on_saved, transaction_type=None, transaction=None):
        super().__init__(parent)

        self._on_saved = on_saved
        self._transaction = transaction
        self._editing = transaction is not None

        if self._editing:
            self._type = transaction[2]
            title = f"Editar movimiento #{transaction[0]}"
            accent = "PRIMARY"
        else:
            self._type = transaction_type
            title = "Nuevo ingreso" if transaction_type == "income" else "Nuevo gasto"
            accent = "SUCCESS" if transaction_type == "income" else "DANGER"

        self.title(title)
        self.geometry("440x600" if self._editing else "440x540")
        self.resizable(False, False)
        self.configure(fg_color=pair("BACKGROUND"))
        self.transient(parent)

        ctk.CTkLabel(
            self, text=title, font=font(typography.TITLE_WINDOW),
            text_color=pair(accent),
        ).pack(pady=(22, 12))

        form = ctk.CTkFrame(self, fg_color="transparent")
        form.pack(fill="x", padx=36)

        self._type_box = None

        if self._editing:
            self._label(form, "Tipo de movimiento")
            self._type_box = ctk.CTkComboBox(
                form, values=list(TYPE_BY_LABEL), state="readonly",
                command=self._on_type_changed,
            )
            self._type_box.set(LABEL_BY_TYPE[self._type])
            self._type_box.pack(fill="x", pady=(2, 10))

        self._label(form, "Importe (€)")
        self._amount = ctk.CTkEntry(form, placeholder_text="0,00")
        self._amount.pack(fill="x", pady=(2, 10))

        self._label(form, "Categoría")
        self._category = ctk.CTkComboBox(form, values=get_categories(self._type))
        self._category.pack(fill="x", pady=(2, 10))

        self._label(form, "Descripción (opcional)")
        self._description = ctk.CTkEntry(form)
        self._description.pack(fill="x", pady=(2, 10))

        self._label(form, "Fecha (AAAA-MM-DD)")
        self._date = ctk.CTkEntry(form)
        self._date.pack(fill="x", pady=(2, 14))

        if self._editing:
            self._amount.insert(0, f"{transaction[5]:.2f}")
            self._category.set(transaction[3])
            self._description.insert(0, transaction[4] or "")
            self._date.insert(0, transaction[1])
        else:
            self._category.set("")
            self._date.insert(0, date.today().isoformat())

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(pady=4)

        ctk.CTkButton(
            buttons, text="Guardar", command=self._save, width=130, height=36,
            fg_color=pair("PRIMARY" if self._editing else accent),
            text_color=pair("TEXT_ON_ACCENT"),
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            buttons, text="Cancelar", command=self.destroy, width=110, height=36,
            fg_color=pair("BUTTON_NEUTRAL"), text_color=pair("TEXT"),
            hover_color=pair("BORDER"),
        ).pack(side="left", padx=6)

        self.bind("<Return>", lambda event: self._save())
        self.bind("<Escape>", lambda event: self.destroy())

        # CTkToplevel necesita un pequeño retardo antes de tomar el foco
        self.after(150, self._take_focus)

    @staticmethod
    def _label(parent, text):
        ctk.CTkLabel(
            parent, text=text, anchor="w",
            font=font(typography.LABEL_BOLD), text_color=pair("TEXT"),
        ).pack(fill="x")

    def _take_focus(self):
        try:
            self.grab_set()
            self._amount.focus()
        except tk.TclError:
            pass  # la ventana se cerró antes de mostrarse

    def _on_type_changed(self, choice=None):
        self._type = TYPE_BY_LABEL[self._type_box.get()]
        self._category.configure(values=get_categories(self._type))

    # ----------------------------------------------------------------- guardar
    def _save(self):

        category = self._category.get().strip()
        transaction_date = self._date.get().strip()

        try:
            if self._editing:
                edit_transaction(
                    self._transaction[0], self._type, category,
                    self._description.get().strip(), self._amount.get(),
                    transaction_date,
                )
            else:
                register_transaction(
                    self._type, category,
                    self._description.get().strip(), self._amount.get(),
                    transaction_date,
                )

        except ValueError as error:
            messagebox.showerror("Datos no válidos", str(error), parent=self)
            return

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se ha podido guardar el movimiento:\n{error}",
                parent=self,
            )
            return

        self._on_saved()

        alert = None

        if self._type == "expense":
            try:
                alert = check_budget_alert(category, transaction_date)
            except Exception:
                alert = None  # el aviso es opcional: nunca debe impedir guardar

        message, level = save_message(self._editing, alert)

        if level == "warning":
            messagebox.showwarning("Presupuesto superado", message, parent=self)
        else:
            messagebox.showinfo("Movimiento guardado", message, parent=self)

        self.destroy()