
import os
import tkinter as tk

# Work from the folder where app.py lives, so "holidays.json" and "logo.ico" are always found
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Windows only: ask for sharp text on high-resolution screens. Must happen BEFORE tk.Tk().
try:
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

from ui.main_window import MainWindow  # noqa: E402  (imports bridge.py, which imports core/opperation.py)


def main():
    root = tk.Tk()
    try:
        root.iconbitmap("logo.ico")
    except tk.TclError:
        pass                        # no logo.ico next to app.py: keep the default icon
    MainWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
