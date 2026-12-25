from tkinter import messagebox

from database.db import initialize_database
from services.recurring_manager import safe_generate_due_transactions
from ui.main_window import MainWindow
from ui.startup_logic import startup_message

# Pequeño retardo para que la ventana ya esté dibujada cuando sale el aviso
NOTICE_DELAY_MS = 600


def show_startup_notice(window, summary):
    """Avisa de los movimientos recurrentes creados al abrir (si hay algo
    que contar; en un arranque normal no molesta)."""

    message = startup_message(summary)

    if message is None:
        return

    title, text, level = message
    show = messagebox.showwarning if level == "warning" else messagebox.showinfo

    window.after(NOTICE_DELAY_MS, lambda: show(title, text, parent=window))


def main():

    initialize_database()

    # Antes de crear la ventana, para que Inicio y Movimientos ya los incluyan
    summary = safe_generate_due_transactions()

    window = MainWindow()

    show_startup_notice(window, summary)

    window.mainloop()


if __name__ == "__main__":
    main()