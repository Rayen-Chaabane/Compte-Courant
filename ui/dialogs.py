"""Pop-up windows: Edit operation, Shortcuts, About, and Sign In / Register."""
import tkinter as tk
from tkinter import ttk

import auth_db
from ui.widgets import LabeledEntry
from utils import parse_date, parse_decimal, parse_label


class _Dialog(tk.Toplevel):
    """Base for modal dialogs: centered on the parent, Escape closes it."""

    def __init__(self, parent, title, palette):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=palette["card"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.bind("<Escape>", lambda _event: self.destroy())

    def _center_on(self, parent):
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")


class EditOperationDialog(_Dialog):
    """Edit an operation's label, amount and date."""

    def __init__(self, parent, palette, label, amount, day, on_save):
        super().__init__(parent, "Edit operation", palette)
        self.on_save = on_save

        body = ttk.Frame(self, style="Card.TFrame", padding=20)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)

        self.label = LabeledEntry(body, "Label", parse_label, width=32)
        self.amount = LabeledEntry(body, "Amount (+ credit / - debit)", parse_decimal, width=32)
        self.day = LabeledEntry(body, "Date (YYYY-MM-DD)", parse_date, width=32)
        for row, (field, value) in enumerate(((self.label, label), (self.amount, amount), (self.day, day))):
            field.set_text(value)
            field.grid(row=row, column=0, sticky="ew")
            field.bind_return(self._save)

        buttons = ttk.Frame(body, style="Card.TFrame")
        buttons.grid(row=3, column=0, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Cancel", style="Secondary.TButton",
                   command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Save", style="Primary.TButton",
                   command=self._save).pack(side="right")

        self._center_on(parent)
        self.label.focus_entry()

    def _save(self, _event=None):
        label = self.label.validate()
        amount = self.amount.validate()
        day = self.day.validate()
        if amount is None or day is None:
            return
        self.on_save(label, amount, day)
        self.destroy()


class InfoDialog(_Dialog):
    """A title, a two-column table of text, and a Close button."""

    def __init__(self, parent, palette, title, heading, rows):
        super().__init__(parent, title, palette)
        body = ttk.Frame(self, style="Card.TFrame", padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=heading, style="CardValue.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        for i, (left, right) in enumerate(rows, start=1):
            ttk.Label(body, text=left, style="CardMuted.TLabel").grid(
                row=i, column=0, sticky="w", padx=(0, 22), pady=3)
            ttk.Label(body, text=right, style="Card.TLabel").grid(row=i, column=1, sticky="w", pady=3)
        ttk.Button(body, text="Close", style="Primary.TButton", command=self.destroy).grid(
            row=len(rows) + 1, column=0, columnspan=2, sticky="e", pady=(16, 0))
        self._center_on(parent)


class AuthDialog(_Dialog):
    """Modal Sign In / Create Account dialog backed by auth_db."""

    def __init__(self, parent, palette, initial_mode="login", allow_guest=True):
        super().__init__(parent, "Account — Compte Courant", palette)
        self.user = None
        self.mode = initial_mode

        body = ttk.Frame(self, style="Card.TFrame", padding=24)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)

        self.heading = ttk.Label(body, text="", style="CardValue.TLabel")
        self.heading.grid(row=0, column=0, sticky="w")
        self.sub = ttk.Label(body, text="", style="CardMuted.TLabel")
        self.sub.grid(row=1, column=0, sticky="w", pady=(2, 14))

        ttk.Label(body, text="Username", style="Card.TLabel").grid(row=2, column=0, sticky="w")
        self.username_entry = ttk.Entry(body, width=32)
        self.username_entry.grid(row=3, column=0, sticky="ew", pady=(3, 10))

        ttk.Label(body, text="Password", style="Card.TLabel").grid(row=4, column=0, sticky="w")
        self.password_entry = ttk.Entry(body, width=32, show="•")
        self.password_entry.grid(row=5, column=0, sticky="ew", pady=(3, 10))

        self.confirm_label = ttk.Label(body, text="Confirm password", style="Card.TLabel")
        self.confirm_entry = ttk.Entry(body, width=32, show="•")

        self.error_label = ttk.Label(body, text="", style="Error.TLabel")
        self.error_label.grid(row=8, column=0, sticky="w", pady=(0, 8))

        self.submit_btn = ttk.Button(body, text="", style="Primary.TButton", command=self._submit)
        self.submit_btn.grid(row=9, column=0, sticky="ew", pady=(4, 8))

        footer = ttk.Frame(body, style="Card.TFrame")
        footer.grid(row=10, column=0, sticky="ew")
        self.toggle_btn = ttk.Button(footer, text="", style="Secondary.TButton", command=self._toggle_mode)
        self.toggle_btn.pack(side="left")
        if allow_guest:
            ttk.Button(footer, text="Continue as Guest", style="Secondary.TButton",
                       command=self.destroy).pack(side="right")

        for entry in (self.username_entry, self.password_entry, self.confirm_entry):
            entry.bind("<Return>", self._submit)

        self._apply_mode()
        self._center_on(parent)
        self.username_entry.focus_set()

    def _apply_mode(self):
        self.error_label.configure(text="")
        if self.mode == "login":
            self.heading.configure(text="Sign in")
            self.sub.configure(text="Access your saved calculation history.")
            self.confirm_label.grid_remove()
            self.confirm_entry.grid_remove()
            self.submit_btn.configure(text="Sign in")
            self.toggle_btn.configure(text="Create account")
        else:
            self.heading.configure(text="Create account")
            self.sub.configure(text="Your calculations will be saved privately in SQLite.")
            self.confirm_label.grid(row=6, column=0, sticky="w")
            self.confirm_entry.grid(row=7, column=0, sticky="ew", pady=(3, 10))
            self.submit_btn.configure(text="Register & Sign in")
            self.toggle_btn.configure(text="Back to Sign in")

    def _toggle_mode(self):
        self.mode = "register" if self.mode == "login" else "login"
        self._apply_mode()

    def _submit(self, _event=None):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        try:
            if self.mode == "register":
                if password != self.confirm_entry.get():
                    raise ValueError("Passwords do not match.")
                self.user = auth_db.register_user(username, password)
            else:
                self.user = auth_db.authenticate_user(username, password)
        except ValueError as error:
            self.error_label.configure(text=str(error))
            return
        self.destroy()