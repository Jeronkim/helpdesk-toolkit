"""Entry point. Run this file."""
import tkinter as tk

from ui.dashboard import HelpdeskApp

if __name__ == "__main__":
    window = tk.Tk()
    HelpdeskApp(window)
    window.mainloop()
