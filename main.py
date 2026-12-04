import tkinter as tk

from database.db import initialize_database
from ui.main_window import MainWindow


def main():

    initialize_database()

    root = tk.Tk()

    app = MainWindow(root)

    root.mainloop()


if __name__ == "__main__":
    main()