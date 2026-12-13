"""Entry point for Fantasy XI – Fantasy Cricket Team Management and Scoring System."""

import tkinter as tk

from database.db_connection import initialize_database
from gui.main_window import FantasyXIApp


def main() -> None:
    initialize_database()
    root = tk.Tk()
    FantasyXIApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
