import customtkinter as ctk

from theme import typography
from ui.components.logic import (
    progress_fraction,
    status_color_name,
    status_text,
    status_text_color_name,
)
from ui.components.style import font, pair


class BudgetProgress(ctk.CTkFrame):
    """Barra de progreso con título, estado y detalle (para presupuestos
    y, más adelante, objetivos de ahorro)."""

    def __init__(self, master, title="", marker=None):
        super().__init__(master, fg_color="transparent")

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x")

        # Punto con el color de la categoría; `marker` es (claro, oscuro)
        if marker is not None:
            ctk.CTkLabel(
                top, text="●", font=font(typography.BODY_BOLD),
                text_color=marker,
            ).pack(side="left", padx=(0, 6))

        self._title = ctk.CTkLabel(
            top, text=title,
            font=font(typography.BODY_BOLD),
            text_color=pair("TEXT_TITLE"),
        )
        self._title.pack(side="left")

        self._status = ctk.CTkLabel(
            top, text="",
            font=font(typography.SMALL_BOLD),
            text_color=pair("TEXT_MUTED"),
        )
        self._status.pack(side="right")

        self._bar = ctk.CTkProgressBar(
            self, height=12, corner_radius=6,
            fg_color=pair("PROGRESS_TRACK"),
        )
        self._bar.pack(fill="x", pady=(4, 2))
        self._bar.set(0)

        self._detail = ctk.CTkLabel(
            self, text="", anchor="w",
            font=font(typography.SMALL),
            text_color=pair("TEXT_MUTED"),
        )
        self._detail.pack(fill="x")

    def update_progress(self, percent, status="ok", title=None, detail=""):
        """`status`: 'ok', 'warning' o 'exceeded' (los de budget_manager)."""

        if title is not None:
            self._title.configure(text=title)

        color = pair(status_color_name(status))

        self._bar.configure(progress_color=color)
        self._bar.set(progress_fraction(percent))

        self._status.configure(
            text=status_text(status),
            text_color=pair(status_text_color_name(status)),
        )
        self._detail.configure(text=detail)