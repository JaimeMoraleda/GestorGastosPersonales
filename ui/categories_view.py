"""Pantalla de categorías: crear, editar, archivar, fusionar y eliminar."""

from tkinter import messagebox

import customtkinter as ctk

from services.category_manager import (
    COLOR_CHOICES,
    archive_category,
    delete_category,
    list_categories,
    restore_category,
)
from theme import typography
from ui.category_logic import (
    TYPE_TABS,
    archive_message,
    counts_text,
    delete_message,
    display_name,
    empty_message,
    merge_targets,
    usage_text,
    visible_categories,
)
from ui.components.empty_state import EmptyState
from ui.components.style import font, pair
from ui.dialogs.category_dialog import CategoryDialog, MergeDialog


class CategoriesView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.frame = self

        self._type = "expense"
        self._show_archived = False
        self._selected_id = None
        self._categories = []        # las del tipo actual (con archivadas)
        self._rows = {}              # id -> fila dibujada

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            inner, text="Categorías", anchor="w",
            font=font(typography.TITLE_WINDOW), text_color=pair("TEXT_TITLE"),
        ).pack(anchor="w")

        self._subtitle = ctk.CTkLabel(
            inner, text="", anchor="w",
            font=font(typography.BODY), text_color=pair("TEXT_MUTED"),
        )
        self._subtitle.pack(anchor="w", pady=(0, 12))

        # --- tipo y archivadas
        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")

        self._tab_buttons = {}

        for label in TYPE_TABS:
            button = ctk.CTkButton(
                top, text=label, width=110, height=34,
                command=lambda l=label: self._on_tab(l),
            )
            button.pack(side="left", padx=(0, 6))
            self._tab_buttons[label] = button

        self._style_tabs()

        self._archived_switch = ctk.CTkSwitch(
            top, text="Mostrar archivadas", command=self._on_archived_toggle,
            font=font(typography.LABEL), text_color=pair("TEXT"),
            progress_color=pair("PRIMARY"),
        )
        self._archived_switch.pack(side="right")

        # --- acciones
        actions = ctk.CTkFrame(inner, fg_color="transparent")
        actions.pack(fill="x", pady=(12, 10))

        self._buttons = {}
        self._button_styles = {}

        self._add_button(actions, "new", "+ Nueva categoría", self.add, "PRIMARY")
        self._add_button(actions, "edit", "Editar", self.edit_selected, "BUTTON_NEUTRAL",
                         text_color="TEXT")
        self._add_button(actions, "archive", "Archivar", self.toggle_archive_selected,
                         "BUTTON_NEUTRAL", text_color="TEXT")
        self._add_button(actions, "merge", "Fusionar…", self.merge_selected,
                         "BUTTON_NEUTRAL", text_color="TEXT")
        self._add_button(actions, "delete", "Eliminar", self.delete_selected,
                         "DANGER")

        # --- lista
        card = ctk.CTkFrame(
            inner, corner_radius=12, fg_color=pair("SURFACE"),
            border_width=1, border_color=pair("BORDER"),
        )
        card.pack(fill="both", expand=True)

        self._list = ctk.CTkScrollableFrame(card, fg_color="transparent")
        self._list.pack(fill="both", expand=True, padx=6, pady=6)

    # ---------------------------------------------------------------- piezas
    def _add_button(self, parent, key, text, command, color, text_color="TEXT_ON_ACCENT"):
        button = ctk.CTkButton(
            parent, text=text, command=command, height=36,
            fg_color=pair(color), text_color=pair(text_color),
            text_color_disabled=pair("TEXT_MUTED"),
        )
        button.pack(side="left", padx=(0, 8))
        self._buttons[key] = button
        self._button_styles[key] = (color, text_color)

    def _window(self):
        return self.winfo_toplevel()

    def _selected(self):
        return next((c for c in self._categories if c["id"] == self._selected_id), None)

    # ----------------------------------------------------------------- datos
    def refresh(self):
        """La navegación lo llama cada vez que se muestra la pantalla."""

        try:
            self._categories = list_categories(
                self._type, include_inactive=True, with_usage=True
            )
        except Exception as error:
            messagebox.showerror(
                "Error",
                f"No se han podido cargar las categorías:\n{error}",
                parent=self._window(),
            )
            return

        self._subtitle.configure(text=counts_text(self._categories))

        visible = visible_categories(self._categories, self._show_archived)

        if self._selected_id not in {c["id"] for c in visible}:
            self._selected_id = None

        for child in self._list.winfo_children():
            child.destroy()

        self._rows = {}

        if not visible:
            title, message, action_text = empty_message(
                self._type, has_archived=bool(self._categories)
            )
            EmptyState(
                self._list, title, message,
                action_text=action_text, action=self.add,
            ).pack(fill="x")
        else:
            for category in visible:
                self._build_row(category)

        self._update_actions()

    def _build_row(self, category):

        active = category["active"]

        row = ctk.CTkFrame(self._list, corner_radius=8, fg_color="transparent")
        row.pack(fill="x", padx=4, pady=2)

        parts = [row]

        dot = ctk.CTkFrame(
            row, width=14, height=14, corner_radius=7,
            fg_color=category["color"],
        )
        dot.pack(side="left", padx=(14, 12), pady=15)
        parts.append(dot)

        name = ctk.CTkLabel(
            row, text=display_name(category["name"], category["icon"]),
            anchor="w", font=font(typography.BODY_BOLD),
            text_color=pair("TEXT_TITLE" if active else "TEXT_MUTED"),
        )
        name.pack(side="left")
        parts.append(name)

        usage = ctk.CTkLabel(
            row, text=usage_text(category["transactions"], category["budgets"]),
            anchor="e", font=font(typography.SMALL), text_color=pair("TEXT_MUTED"),
        )
        usage.pack(side="right", padx=(8, 16))
        parts.append(usage)

        if not active:
            badge = ctk.CTkLabel(
                row, text="Archivada", font=font(typography.SMALL_BOLD),
                text_color=pair("WARNING_TEXT"),
            )
            badge.pack(side="right", padx=8)
            parts.append(badge)

        for widget in parts:
            widget.bind("<Button-1>", lambda event, i=category["id"]: self._select(i))
            widget.bind("<Double-Button-1>", lambda event, i=category["id"]: self._open(i))

        self._rows[category["id"]] = row

        if category["id"] == self._selected_id:
            row.configure(fg_color=pair("SELECTION"))

    def _select(self, category_id):

        if self._selected_id in self._rows:
            self._rows[self._selected_id].configure(fg_color="transparent")

        self._selected_id = category_id

        if category_id in self._rows:
            self._rows[category_id].configure(fg_color=pair("SELECTION"))

        self._update_actions()

    def _open(self, category_id):
        self._select(category_id)
        self.edit_selected()

    def _style_tabs(self):
        """Resalta la pestaña del tipo que se está viendo."""

        active_label = next(l for l, t in TYPE_TABS.items() if t == self._type)

        for label, button in self._tab_buttons.items():
            if label == active_label:
                button.configure(
                    fg_color=pair("PRIMARY"), hover_color=pair("PRIMARY"),
                    text_color=pair("TEXT_ON_ACCENT"),
                )
            else:
                button.configure(
                    fg_color=pair("BUTTON_NEUTRAL"), hover_color=pair("BORDER"),
                    text_color=pair("TEXT"),
                )

    def _update_actions(self):

        selected = self._selected()

        for key in ("edit", "archive", "merge", "delete"):
            color, text_color = self._button_styles[key]

            if selected:
                self._buttons[key].configure(
                    state="normal", fg_color=pair(color),
                    text_color=pair(text_color),
                )
            else:
                # Sin selección todos se ven apagados (el rojo también)
                self._buttons[key].configure(
                    state="disabled", fg_color=pair("BUTTON_NEUTRAL"),
                )

        archive_text = "Restaurar" if selected and not selected["active"] else "Archivar"
        self._buttons["archive"].configure(text=archive_text)

    # ---------------------------------------------------------------- eventos
    def _on_tab(self, label):
        self._type = TYPE_TABS[label]
        self._selected_id = None
        self._style_tabs()
        self.refresh()

    def _on_archived_toggle(self):
        self._show_archived = bool(self._archived_switch.get())
        self.refresh()

    # --------------------------------------------------------------- acciones
    def add(self):
        # Mismo color que elegiría el servicio por sí solo
        suggested = COLOR_CHOICES[len(self._categories) % len(COLOR_CHOICES)]

        CategoryDialog(
            self._window(), on_saved=self.refresh,
            transaction_type=self._type, suggested_color=suggested,
        )

    def edit_selected(self):

        category = self._selected()

        if category is None:
            return

        CategoryDialog(self._window(), on_saved=self.refresh, category=category)

    def toggle_archive_selected(self):

        category = self._selected()

        if category is None:
            return

        try:
            if category["active"]:
                if not messagebox.askyesno(
                    "Archivar categoría", archive_message(category["name"]),
                    parent=self._window(),
                ):
                    return
                archive_category(category["id"])
            else:
                restore_category(category["id"])

        except Exception as error:
            messagebox.showerror("Error", str(error), parent=self._window())

        self.refresh()

    def merge_selected(self):

        category = self._selected()

        if category is None:
            return

        targets = merge_targets(self._categories, category)

        if not targets:
            messagebox.showinfo(
                "Fusionar categorías",
                "Necesitas otra categoría activa del mismo tipo para poder "
                "fusionar.",
                parent=self._window(),
            )
            return

        MergeDialog(
            self._window(), on_saved=self.refresh,
            source=category, targets=targets,
        )

    def delete_selected(self):

        category = self._selected()

        if category is None:
            return

        window = self._window()

        if not messagebox.askyesno(
            "Eliminar categoría", delete_message(category["name"]), parent=window,
        ):
            return

        try:
            delete_category(category["id"])

        except ValueError as error:
            # Se usa en movimientos o presupuestos: se explica qué hacer
            messagebox.showwarning("No se puede eliminar", str(error), parent=window)

        except Exception as error:
            messagebox.showerror(
                "Error", f"No se ha podido eliminar la categoría:\n{error}",
                parent=window,
            )

        self.refresh()