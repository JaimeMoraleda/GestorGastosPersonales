"""Diálogos de categorías: crear / editar y fusionar."""

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from services.category_manager import (
    COLOR_CHOICES,
    ICON_CHOICES,
    create_category,
    edit_category,
    merge_categories,
)
from theme import typography
from ui.category_logic import (
    display_name,
    merge_preview,
    merge_summary,
    rename_warning,
)
from ui.components.style import font, pair

ICONS_PER_ROW = 10
COLORS_PER_ROW = 6


def _label(parent, text):
    ctk.CTkLabel(
        parent, text=text, anchor="w",
        font=font(typography.LABEL_BOLD), text_color=pair("TEXT"),
    ).pack(fill="x", pady=(10, 2))


class _BaseDialog(ctk.CTkToplevel):
    """Ventana modal con Esc para cerrar."""

    def __init__(self, parent, title, geometry):
        super().__init__(parent)

        self.title(title)
        self.geometry(geometry)
        self.resizable(False, False)
        self.configure(fg_color=pair("BACKGROUND"))
        self.transient(parent)

        self.bind("<Escape>", lambda event: self.destroy())

        # CTkToplevel necesita un pequeño retardo antes de tomar el foco
        self.after(150, self._take_focus)

    def _focus_target(self):
        return None

    def _take_focus(self):
        try:
            self.grab_set()
            target = self._focus_target()
            if target is not None:
                target.focus()
        except tk.TclError:
            pass  # la ventana se cerró antes de mostrarse


class CategoryDialog(_BaseDialog):
    """Crear una categoría (`transaction_type`) o editar una (`category`,
    un diccionario de list_categories con uso)."""

    def __init__(
        self, parent, on_saved, transaction_type=None, category=None,
        suggested_color=None,
    ):
        editing = category is not None

        if editing:
            title = "Editar categoría"
            category_type = category["type"]
        else:
            category_type = transaction_type
            title = (
                "Nueva categoría de ingresos"
                if category_type == "income" else "Nueva categoría de gastos"
            )

        super().__init__(parent, title, "500x640")

        self._on_saved = on_saved
        self._category = category
        self._type = category_type
        self._color = (
            category["color"] if editing else (suggested_color or COLOR_CHOICES[0])
        )

        self._name_var = tk.StringVar(value=category["name"] if editing else "")
        self._icon_var = tk.StringVar(value=category["icon"] if editing else "")

        ctk.CTkLabel(
            self, text=title, font=font(typography.TITLE_WINDOW),
            text_color=pair("PRIMARY"),
        ).pack(pady=(22, 8))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="x", padx=36)

        self._build_preview(body)

        _label(body, "Nombre")
        self._name_entry = ctk.CTkEntry(body, textvariable=self._name_var)
        self._name_entry.pack(fill="x")

        _label(body, "Color")
        self._build_colors(body)

        _label(body, "Icono (opcional)")
        self._build_icons(body)

        if editing and (category["transactions"] or category["budgets"]):
            ctk.CTkLabel(
                body, anchor="w", justify="left", wraplength=420,
                text="Si cambias el nombre, se actualizarán también sus "
                     "movimientos y presupuestos.",
                font=font(typography.SMALL), text_color=pair("TEXT_MUTED"),
            ).pack(fill="x", pady=(12, 0))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(pady=(18, 0))

        ctk.CTkButton(
            buttons, text="Guardar", command=self._save, width=130, height=36,
            fg_color=pair("PRIMARY"), text_color=pair("TEXT_ON_ACCENT"),
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            buttons, text="Cancelar", command=self.destroy, width=110, height=36,
            fg_color=pair("BUTTON_NEUTRAL"), text_color=pair("TEXT"),
            hover_color=pair("BORDER"),
        ).pack(side="left", padx=6)

        self.bind("<Return>", lambda event: self._save())

        self._name_var.trace_add("write", lambda *args: self._update_preview())
        self._icon_var.trace_add("write", lambda *args: self._update_preview())
        self._update_preview()

    def _focus_target(self):
        return self._name_entry

    # --------------------------------------------------------------- piezas
    def _build_preview(self, parent):

        card = ctk.CTkFrame(
            parent, corner_radius=10, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )
        card.pack(fill="x", pady=(4, 0))

        self._dot = ctk.CTkFrame(
            card, width=16, height=16, corner_radius=8, fg_color=self._color,
        )
        self._dot.pack(side="left", padx=(16, 12), pady=18)

        self._preview = ctk.CTkLabel(
            card, text="", anchor="w", font=font(typography.HEADING),
        )
        self._preview.pack(side="left")

    def _update_preview(self):

        name = " ".join(self._name_var.get().split())

        if name:
            self._preview.configure(
                text=display_name(name, self._icon_var.get()),
                text_color=pair("TEXT_TITLE"),
            )
        else:
            self._preview.configure(
                text="Nombre de la categoría", text_color=pair("TEXT_MUTED"),
            )

        self._dot.configure(fg_color=self._color)

    def _build_colors(self, parent):

        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="x")

        self._swatches = []

        for index, color in enumerate(COLOR_CHOICES):
            button = ctk.CTkButton(
                grid, text="", width=34, height=34, corner_radius=17,
                fg_color=color, hover_color=color,
                border_color=pair("TEXT_TITLE"),
                command=lambda c=color: self._set_color(c),
            )
            button.grid(
                row=index // COLORS_PER_ROW, column=index % COLORS_PER_ROW,
                padx=(0, 10), pady=(0, 8),
            )
            self._swatches.append((color, button))

        self._mark_selected_color()

    def _mark_selected_color(self):
        for color, button in self._swatches:
            button.configure(border_width=3 if color.upper() == self._color.upper() else 0)

    def _set_color(self, color):
        self._color = color
        self._mark_selected_color()
        self._update_preview()

    def _build_icons(self, parent):

        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="x")

        for index, icon in enumerate(ICON_CHOICES):
            ctk.CTkButton(
                grid, text=icon, width=36, height=36,
                font=font(typography.BODY),
                fg_color=pair("BUTTON_NEUTRAL"), hover_color=pair("BORDER"),
                text_color=pair("TEXT"),
                command=lambda i=icon: self._icon_var.set(i),
            ).grid(
                row=index // ICONS_PER_ROW, column=index % ICONS_PER_ROW,
                padx=(0, 4), pady=(0, 4),
            )

        custom = ctk.CTkFrame(parent, fg_color="transparent")
        custom.pack(fill="x", pady=(6, 0))

        ctk.CTkLabel(
            custom, text="Otro:", font=font(typography.LABEL),
            text_color=pair("TEXT_MUTED"),
        ).pack(side="left")

        ctk.CTkEntry(
            custom, textvariable=self._icon_var, width=90, justify="center",
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            custom, text="Sin icono", width=90, height=28,
            fg_color=pair("BUTTON_NEUTRAL"), hover_color=pair("BORDER"),
            text_color=pair("TEXT"),
            command=lambda: self._icon_var.set(""),
        ).pack(side="left")

    # --------------------------------------------------------------- guardar
    def _save(self):

        name = " ".join(self._name_var.get().split())
        icon = self._icon_var.get().strip()

        try:
            if self._category is not None:
                old = self._category

                warning = rename_warning(
                    old["name"], name, old["transactions"], old["budgets"]
                )

                if warning and not messagebox.askyesno(
                    "Cambiar el nombre", warning, parent=self
                ):
                    return

                edit_category(old["id"], name, self._color, icon)

            else:
                create_category(name, self._type, self._color, icon)

        except ValueError as error:
            messagebox.showerror("Datos no válidos", str(error), parent=self)
            return

        except Exception as error:
            messagebox.showerror(
                "Error", f"No se ha podido guardar la categoría:\n{error}",
                parent=self,
            )
            return

        self._on_saved()
        self.destroy()


class MergeDialog(_BaseDialog):
    """Fusiona `source` (diccionario con uso) dentro de otra categoría."""

    def __init__(self, parent, on_saved, source, targets):
        super().__init__(parent, "Fusionar categorías", "480x340")

        self._on_saved = on_saved
        self._source = source
        self._targets = {c["name"]: c["id"] for c in targets}

        ctk.CTkLabel(
            self, text="Fusionar categorías", font=font(typography.TITLE_WINDOW),
            text_color=pair("PRIMARY"),
        ).pack(pady=(22, 4))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="x", padx=36)

        ctk.CTkLabel(
            body, anchor="w", justify="left", wraplength=400,
            text=f"Todo lo de «{source['name']}» pasará a la categoría que elijas.",
            font=font(typography.BODY), text_color=pair("TEXT"),
        ).pack(fill="x", pady=(6, 0))

        _label(body, "Fusionar dentro de")
        self._target_box = ctk.CTkComboBox(
            body, values=list(self._targets), state="readonly",
            command=lambda choice: self._update_preview(),
        )
        self._target_box.set("")
        self._target_box.pack(fill="x")

        self._preview = ctk.CTkLabel(
            body, anchor="w", justify="left", wraplength=400,
            font=font(typography.LABEL), text_color=pair("TEXT_MUTED"),
        )
        self._preview.pack(fill="x", pady=(16, 0))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(pady=(22, 0))

        ctk.CTkButton(
            buttons, text="Fusionar", command=self._merge, width=130, height=36,
            fg_color=pair("PRIMARY"), text_color=pair("TEXT_ON_ACCENT"),
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            buttons, text="Cancelar", command=self.destroy, width=110, height=36,
            fg_color=pair("BUTTON_NEUTRAL"), text_color=pair("TEXT"),
            hover_color=pair("BORDER"),
        ).pack(side="left", padx=6)

        self._update_preview()

    def _update_preview(self):
        self._preview.configure(
            text=merge_preview(
                self._source["name"], self._target_box.get(),
                self._source["transactions"], self._source["budgets"],
            )
        )

    def _merge(self):

        target_id = self._targets.get(self._target_box.get())

        if target_id is None:
            messagebox.showerror(
                "Datos no válidos", "Elige la categoría de destino.", parent=self
            )
            return

        try:
            result = merge_categories(self._source["id"], target_id)

        except ValueError as error:
            messagebox.showerror("No se puede fusionar", str(error), parent=self)
            return

        except Exception as error:
            messagebox.showerror(
                "Error", f"No se ha podido fusionar:\n{error}", parent=self
            )
            return

        self._on_saved()

        messagebox.showinfo(
            "Categorías fusionadas",
            merge_summary(self._source["name"], result),
            parent=self,
        )

        self.destroy()