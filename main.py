from database.db import initialize_database
from ui.main_window import MainWindow


def main():

    initialize_database()

    MainWindow().mainloop()


if __name__ == "__main__":
    main()