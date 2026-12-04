import customtkinter as ctk

from theme import typography
from ui.components.style import font, pair


class EmptyState(ctk.CTkFrame):
    """Mensaje útil cuando una pantalla todavía no tiene información,
    con un botón opcional para dar el primer paso."""

    def __init__(
        self, master, title, message,
        icon="✦", action_text=None, action=None
    ):
        super().__init__(master, fg_color="transparent")

        ctk.CTkLabel(
            self, text=icon, font=font(typography.EMPTY_ICON),
            text_color=pair("TEXT_MUTED"),
        ).pack(pady=(30, 6))

        ctk.CTkLabel(
            self, text=title, font=font(typography.BODY_BOLD),
            text_color=pair("TEXT_TITLE"),
        ).pack()

        ctk.CTkLabel(
            self, text=message, font=font(typography.LABEL),
            text_color=pair("TEXT_MUTED"), justify="center", wraplength=380,
        ).pack(pady=(4, 12))

        if action_text and action:
            ctk.CTkButton(
                self, text=action_text, command=action,
                fg_color=pair("PRIMARY"), text_color=pair("TEXT_ON_ACCENT"),
            ).pack(pady=(0, 24))