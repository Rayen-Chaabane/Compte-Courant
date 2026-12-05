"""The main window: menus, tabs, auth, history, and calculation glue."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import auth_db
import bridge
import storage
from ui import theme
from ui.dialogs import AuthDialog, EditOperationDialog, InfoDialog
from ui.history_tab import HistoryTab
from ui.operations_table import OperationTable
from ui.summary_tab import SummaryTab
from ui.widgets import LabeledEntry, ResultCard, StatusBar, Tooltip
from utils import fmt_dinar, parse_date, parse_decimal, parse_int, parse_label, parse_rate

APP_TITLE = "Compte Courant Rayen App"
MAX_UNDO = 50

PARAMS = (
    ("nbj", "Bank days", parse_int, "Bank days between the operation date and the value date."),
    ("close", "Closing date (YYYY-MM-DD)", parse_date, "Closing date of the account."),
    ("rate", "Overdraft rate %", parse_rate, "Interest rate applied while the account is overdrawn."),
    ("cpfd", "CPFD %", parse_rate, "Commission du Plus Fort Découvert applied to each month's peak overdraft."),
    ("dm", "Debit commission %", parse_rate, "Commission rate on debit movements."),
)

SHORTCUTS = (
    ("Ctrl+N", "New session"), ("Ctrl+O", "Open a session"), ("Ctrl+S", "Save the session"),
    ("Ctrl+Shift+S", "Save the session as..."), ("Ctrl+E", "Export the table to CSV"),
    ("F5 or Ctrl+Enter", "Calculate & save to history"), ("Enter", "Add the operation (inside the form)"),
    ("Ctrl+Z", "Undo the last change"), ("Ctrl+D", "Duplicate the selected operation"),
    ("Delete", "Delete the selected operation"), ("Double-click", "Edit an operation"),
    ("Ctrl+1 / Ctrl+2 / Ctrl+3", "Operations / Summary / History tab"),
)

FILE_TYPES = [("Compte Courant session", "*.json"), ("All files", "*.*")]


class MainWindow:
    def __init__(self, root):
        self.root = root
        auth_db.init_db()
        self.settings = storage.load_settings()
        self.user = None
        self.undo_stack = []
        self.calculated = False
        self.result = None
        self.file_path = None
        self.dirty = False
        self.theme_var = tk.BooleanVar(value=self.settings.get("theme") == "dark")

        root.title(APP_TITLE)
        root.geometry(self.settings.get("size", "1260x820"))
        root.minsize(1080, 720)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.palette = theme.apply_theme(root, self._theme_name())
        root.configure(bg=self.palette["bg"])

        self._build_menu()
        self._build_header()
        self._build_tabs()
        self.status = StatusBar(root)
        self.status.grid(row=2, column=0, sticky="ew")
        self._bind_shortcuts()

        self._restore_parameters()
        self.table.apply_palette(self.palette)
        self.summary.apply_palette(self.palette)
        self.history.apply_palette(self.palette)
        self._refresh()
        self._message("Ready. Fill in the parameters, then add your operations.")
        self.param_fields["nbj"].focus_entry()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Prompt sign-in after the main window renders (user can also choose Guest)
        self.root.after(150, self.open_auth_dialog)

    # ================================================================ building the screen
    def _build_menu(self):
        bar = tk.Menu(self.root)

        file_menu = tk.Menu(bar, tearoff=False)
        file_menu.add_command(label="New session", accelerator="Ctrl+N", command=self.new_session)
        file_menu.add_command(label="Open session...", accelerator="Ctrl+O", command=self.open_session)
        file_menu.add_command(label="Save session", accelerator="Ctrl+S", command=self.save_session)
        file_menu.add_command(label="Save session as...", accelerator="Ctrl+Shift+S",
                              command=self.save_session_as)
        file_menu.add_separator()
        file_menu.add_command(label="Export to CSV...", accelerator="Ctrl+E", command=self.export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_close)
        bar.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(bar, tearoff=False)
        edit_menu.add_command(label="Undo", accelerator="Ctrl+Z", command=self.undo)
        edit_menu.add_separator()
        edit_menu.add_command(label="Edit selected operation...", command=self.edit_selected)
        edit_menu.add_command(label="Duplicate selected", accelerator="Ctrl+D",
                              command=self.duplicate_selected)
        edit_menu.add_command(label="Delete selected", accelerator="Del", command=self.delete_selected)
        edit_menu.add_command(label="Clear all operations", command=self.clear_all)
        bar.add_cascade(label="Edit", menu=edit_menu)

        view_menu = tk.Menu(bar, tearoff=False)
        view_menu.add_checkbutton(label="Dark theme", variable=self.theme_var,
                                  command=self.on_theme_toggle)
        view_menu.add_separator()
        view_menu.add_command(label="Operations", accelerator="Ctrl+1", command=lambda: self.tabs.select(0))
        view_menu.add_command(label="Summary", accelerator="Ctrl+2", command=lambda: self.tabs.select(1))
        view_menu.add_command(label="History", accelerator="Ctrl+3", command=lambda: self.tabs.select(2))
        bar.add_cascade(label="View", menu=view_menu)

        account_menu = tk.Menu(bar, tearoff=False)
        account_menu.add_command(label="Sign in / Switch account...",
                                 command=lambda: self.open_auth_dialog("login"))
        account_menu.add_command(label="Create account...",
                                 command=lambda: self.open_auth_dialog("register"))
        account_menu.add_separator()
        account_menu.add_command(label="Sign out", command=self.sign_out)
        bar.add_cascade(label="Account", menu=account_menu)

        help_menu = tk.Menu(bar, tearoff=False)
        help_menu.add_command(label="Keyboard shortcuts", command=self.show_shortcuts)
        help_menu.add_command(label="About", command=self.show_about)
        bar.add_cascade(label="Help", menu=help_menu)
        self.root.configure(menu=bar)

    def _build_header(self):
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(24, 14))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        left = ttk.Frame(header, style="Header.TFrame")
        left.grid(row=0, column=0, sticky="w")
        ttk.Label(left, text="Compte Courant", style="HeaderTitle.TLabel").pack(anchor="w")
        ttk.Label(left, text="Current account: debit interest, CPFD, movement commission & real cost",
                  style="HeaderSub.TLabel").pack(anchor="w")

        right = ttk.Frame(header, style="Header.TFrame")
        right.grid(row=0, column=1, sticky="e")
        self.user_label = ttk.Label(right, text="Guest", style="HeaderSub.TLabel")
        self.user_label.pack(side="left", padx=(0, 12))
        self.auth_btn = ttk.Button(right, text="Sign in", style="Secondary.TButton",
                                   command=lambda: self.open_auth_dialog("login"))
        self.auth_btn.pack(side="left")

    def _build_tabs(self):
        self.tabs = ttk.Notebook(self.root)
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=12, pady=(10, 0))
        self._build_operations_tab()
        self.summary = SummaryTab(self.tabs)
        self.tabs.add(self.summary, text="  Summary  ")
        self.history = HistoryTab(
            self.tabs,
            on_load=self.load_from_history,
            on_delete=self.delete_from_history,
            on_refresh=self._refresh_history,
        )
        self.tabs.add(self.history, text="  History  ")

    def _build_operations_tab(self):
        tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(tab, text="  Operations  ")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)

        side = ttk.Frame(tab)
        side.grid(row=0, column=0, sticky="ns", padx=(0, 16))
        self._build_parameters_card(side).pack(fill="x")
        self._build_new_operation_card(side).pack(fill="x", pady=(16, 0))

        main = ttk.Frame(tab)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)
        self._build_toolbar(main).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.table = OperationTable(main, on_edit=self.edit_selected,
                                    on_duplicate=self.duplicate_selected,
                                    on_delete=self.delete_selected)
        self.table.grid(row=1, column=0, sticky="nsew")

        results = ttk.Frame(main)
        results.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        for col in range(4):
            results.columnconfigure(col, weight=1, uniform="results")
        self.card_interest = ResultCard(results, "Debit interest (Id)")
        self.card_interest.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.card_commission = ResultCard(results, "Commission (CD)")
        self.card_commission.grid(row=0, column=1, sticky="ew", padx=5)
        self.card_cpfd = ResultCard(results, "CPFD")
        self.card_cpfd.grid(row=0, column=2, sticky="ew", padx=5)
        self.card_agios = ResultCard(results, "Total Agios")
        self.card_agios.grid(row=0, column=3, sticky="ew", padx=(5, 0))

    def _build_parameters_card(self, parent):
        card = ttk.LabelFrame(parent, text=" Parameters ", style="Card.TLabelframe", padding=14)
        card.columnconfigure(0, weight=1, uniform="params")
        card.columnconfigure(1, weight=1, uniform="params")
        self.param_fields = {}
        for i, (key, caption, parser, hint) in enumerate(PARAMS):
            field = LabeledEntry(card, caption, parser, hint)
            field.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0, 10) if i % 2 == 0 else 0)
            self.param_fields[key] = field
        button = ttk.Button(card, text="Calculate", style="Primary.TButton", command=self.calculate)
        button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        Tooltip(button, "Calculate  (F5)")
        return card

    def _build_new_operation_card(self, parent):
        card = ttk.LabelFrame(parent, text=" New operation ", style="Card.TLabelframe", padding=14)
        card.columnconfigure(0, weight=1, uniform="op")
        card.columnconfigure(1, weight=1, uniform="op")
        self.op_label = LabeledEntry(card, "Label", parse_label)
        self.op_label.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.op_amount = LabeledEntry(card, "Amount (+ credit / - debit)", parse_decimal,
                                      "Positive = money in (credit). Negative = money out (debit).")
        self.op_amount.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        self.op_date = LabeledEntry(card, "Date (YYYY-MM-DD)", parse_date)
        self.op_date.grid(row=1, column=1, sticky="ew")
        for field in (self.op_label, self.op_amount, self.op_date):
            field.bind_return(self.add_operation)
        button = ttk.Button(card, text="Add operation", style="Primary.TButton",
                            command=self.add_operation)
        button.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        Tooltip(button, "Add operation  (Enter)")
        return card

    def _build_toolbar(self, parent):
        bar = ttk.Frame(parent)
        ttk.Label(bar, text="Operations", style="Title.TLabel").pack(side="left")
        ttk.Button(bar, text="Clear all", style="Secondary.TButton",
                   command=self.clear_all).pack(side="right")
        ttk.Button(bar, text="Delete", style="Secondary.TButton",
                   command=self.delete_selected).pack(side="right", padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.table.set_filter(self.search_var.get()))
        ttk.Entry(bar, textvariable=self.search_var, width=22).pack(side="right", padx=(0, 12))
        ttk.Label(bar, text="Search").pack(side="right", padx=(0, 6))
        return bar

    def _bind_shortcuts(self):
        self._bind("<Control-n>", self.new_session)
        self._bind("<Control-o>", self.open_session)
        self._bind("<Control-s>", self.save_session)
        self._bind("<Control-S>", self.save_session_as)
        self._bind("<Control-e>", self.export_csv)
        self._bind("<F5>", self.calculate)
        self._bind("<Control-Return>", self.calculate)
        self._bind("<Control-z>", self.undo, skip_in_entry=True)
        self._bind("<Control-d>", self.duplicate_selected, skip_in_entry=True)
        self._bind("<Control-Key-1>", lambda: self.tabs.select(0))
        self._bind("<Control-Key-2>", lambda: self.tabs.select(1))
        self._bind("<Control-Key-3>", lambda: self.tabs.select(2))

    def _bind(self, sequence, command, skip_in_entry=False):
        def handler(event):
            if skip_in_entry and isinstance(event.widget, tk.Entry):
                return None
            command()
            return "break"
        self.root.bind_all(sequence, handler)

    # ================================================================ auth & history
    def open_auth_dialog(self, mode="login"):
        dialog = AuthDialog(self.root, self.palette, initial_mode=mode, allow_guest=True)
        self.root.wait_window(dialog)
        if dialog.user is not None:
            self.user = dialog.user
            self._update_account_ui()
            self._refresh_history()
            self._message(f"Signed in as {self.user['username']}.")

    def sign_out(self):
        if self.user is None:
            self._message("You are already in Guest mode.")
            return
        name = self.user["username"]
        self.user = None
        self._update_account_ui()
        self._refresh_history()
        self._message(f"Signed out ({name}).")

    def _update_account_ui(self):
        if self.user is None:
            self.user_label.configure(text="Guest mode")
            self.auth_btn.configure(text="Sign in", command=lambda: self.open_auth_dialog("login"))
        else:
            self.user_label.configure(text=f"Signed in: {self.user['username']}")
            self.auth_btn.configure(text="Sign out", command=self.sign_out)

    def _refresh_history(self):
        records = auth_db.list_calculations(self.user["id"]) if self.user else []
        self.history.refresh(records, self.user)

    def load_from_history(self, calc_id):
        if self.user is None:
            return
        if not self._confirm_discard():
            return
        record = auth_db.get_calculation(calc_id, self.user["id"])
        if record is None:
            return
        for key, text in record["parameters"].items():
            if key in self.param_fields:
                self.param_fields[key].set_text(str(text))
        self.undo_stack.clear()
        bridge.restore(record["operations"])
        self.file_path = None
        self._invalidate_results()
        self.dirty = False
        self.tabs.select(0)
        self.calculate(save_history=False)
        self._message(f"Loaded '{record['title']}' from history.")

    def delete_from_history(self, calc_id):
        if self.user is None:
            return
        auth_db.delete_calculation(calc_id, self.user["id"])
        self._refresh_history()
        self._message("Calculation deleted from history.")

    # ================================================================ actions on operations
    def add_operation(self, event=None):
        if event is not None and event.state & 0x4:
            return
        label = self.op_label.validate()
        amount = self.op_amount.validate()
        day = self.op_date.validate()
        if amount is None or day is None:
            self._message("Check the highlighted fields.")
            return
        self._push_undo()
        bridge.add(label, amount, day)
        self.op_label.clear()
        self.op_amount.clear()
        self.op_label.focus_entry()
        self._after_change("Operation added.", select=bridge.count() - 1)

    def edit_selected(self, index=None):
        index = self._target(index)
        if index is None:
            return
        op = bridge.operations()[index]
        EditOperationDialog(self.root, self.palette, op["label"], str(op["amount"]),
                            str(op["date_ope"]),
                            on_save=lambda label, amount, day: self._apply_edit(index, label, amount, day))

    def _apply_edit(self, index, label, amount, day):
        self._push_undo()
        bridge.update(index, label, amount, day)
        self._after_change("Operation updated.", select=index)

    def duplicate_selected(self, index=None):
        index = self._target(index)
        if index is None:
            return
        op = bridge.operations()[index]
        self._push_undo()
        bridge.add(op["label"], op["amount"], op["date_ope"])
        self._after_change("Operation duplicated.", select=bridge.count() - 1)

    def delete_selected(self, index=None):
        index = self._target(index)
        if index is None:
            return
        self._push_undo()
        bridge.delete(index)
        self._after_change("Operation deleted. Press Ctrl+Z to undo.")

    def clear_all(self):
        count = bridge.count()
        if count == 0:
            return
        if not messagebox.askyesno("Clear all", f"Remove all {count} operations?", parent=self.root):
            return
        self._push_undo()
        bridge.restore([])
        self._after_change("All operations removed. Press Ctrl+Z to undo.")

    def undo(self):
        if not self.undo_stack:
            self._message("Nothing to undo.")
            return
        bridge.restore(self.undo_stack.pop())
        self._after_change("Last change undone.")

    def calculate(self, save_history=True):
        if bridge.count() == 0:
            messagebox.showwarning("Nothing to calculate", "Add at least one operation first.",
                                   parent=self.root)
            return
        params = self._read_parameters()
        if params is None:
            self._message("Check the highlighted parameters.")
            return
        try:
            self.result = bridge.calculate(params)
        except Exception as error:
            messagebox.showerror("Calculation failed", f"{type(error).__name__}: {error}",
                                 parent=self.root)
            return
        self.calculated = True
        saved_note = ""
        if save_history and self.user is not None:
            title = os.path.basename(self.file_path) if self.file_path else "Workspace calculation"
            auth_db.save_calculation(
                self.user["id"], title, self._parameter_texts(), bridge.snapshot(), self.result
            )
            self._refresh_history()
            saved_note = " (saved to History)"
        self._refresh()
        self._message(f"Calculation done for {bridge.count()} operation(s){saved_note}.")

    # ================================================================ sessions and export
    def new_session(self):
        if not self._confirm_discard():
            return
        self.undo_stack.clear()
        bridge.restore([])
        self.file_path = None
        self._invalidate_results()
        self.dirty = False
        self._refresh()
        self._message("New session.")

    def open_session(self):
        if not self._confirm_discard():
            return
        path = filedialog.askopenfilename(parent=self.root, filetypes=FILE_TYPES)
        if not path:
            return
        try:
            parameters, rows = storage.load_session(path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Cannot open this file", str(error), parent=self.root)
            return
        for key, text in parameters.items():
            self.param_fields[key].set_text(text)
        self.undo_stack.clear()
        bridge.restore(rows)
        self.file_path = path
        self._invalidate_results()
        self.dirty = False
        self._refresh()
        self._message(f"Opened {os.path.basename(path)} ({len(rows)} operations).")

    def save_session(self):
        if self.file_path is None:
            return self.save_session_as()
        return self._write_session(self.file_path)

    def save_session_as(self):
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
                                            filetypes=FILE_TYPES)
        return self._write_session(path) if path else False

    def _write_session(self, path):
        try:
            storage.save_session(path, self._parameter_texts(), bridge.snapshot())
        except OSError as error:
            messagebox.showerror("Cannot save", str(error), parent=self.root)
            return False
        self.file_path = path
        self.dirty = False
        self._update_title()
        self._message(f"Session saved to {os.path.basename(path)}.")
        return True

    def export_csv(self):
        if bridge.count() == 0:
            self._message("Nothing to export yet.")
            return
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv",
                                            filetypes=[("CSV (Excel)", "*.csv")])
        if not path:
            return
        try:
            storage.export_csv(path, bridge.operations(), self.calculated, self.result)
        except OSError as error:
            messagebox.showerror("Cannot export", str(error), parent=self.root)
            return
        note = "" if self.calculated else " (not calculated yet, so the result columns are empty)"
        self._message(f"Exported to {os.path.basename(path)}{note}.")

    # ================================================================ look and help
    def on_theme_toggle(self):
        self.palette = theme.apply_theme(self.root, self._theme_name())
        self.root.configure(bg=self.palette["bg"])
        self.table.apply_palette(self.palette)
        self.summary.apply_palette(self.palette)
        self.history.apply_palette(self.palette)
        self._message("Dark theme on." if self.theme_var.get() else "Light theme on.")

    def show_shortcuts(self):
        InfoDialog(self.root, self.palette, "Keyboard shortcuts", "Keyboard shortcuts", SHORTCUTS)

    def show_about(self):
        InfoDialog(self.root, self.palette, "About", "Compte Courant",
                   (("Version", "3.0"), ("Built with", "Python, Tkinter & SQLite"),
                    ("Calculation", "core/opperation.py (Id, CD, CPFD, Real Cost)")))

    def on_close(self):
        if not self._confirm_discard():
            return
        self.settings.update(theme=self._theme_name(), parameters=self._parameter_texts(),
                             size=f"{self.root.winfo_width()}x{self.root.winfo_height()}")
        storage.save_settings(self.settings)
        self.root.destroy()

    # ================================================================ helpers
    def _theme_name(self):
        return "dark" if self.theme_var.get() else "light"

    def _read_parameters(self):
        values = {key: field.validate() for key, field in self.param_fields.items()}
        if any(value is None for value in values.values()):
            return None
        return bridge.Parameters(nbj=values["nbj"], closedate=values["close"],
                                 overdraft_rate=values["rate"], cpfd=values["cpfd"], dm=values["dm"])

    def _parameter_texts(self):
        return {key: field.text() for key, field in self.param_fields.items()}

    def _restore_parameters(self):
        saved = self.settings.get("parameters", {})
        if not isinstance(saved, dict):
            saved = {}
        for key, field in self.param_fields.items():
            field.set_text(str(saved.get(key, "")))

    def _target(self, index):
        if index is None:
            index = self.table.selected_index()
        if index is None:
            self._message("Select an operation in the table first.")
        return index

    def _push_undo(self):
        self.undo_stack.append(bridge.snapshot())
        del self.undo_stack[:-MAX_UNDO]

    def _invalidate_results(self):
        bridge.strip_results()
        self.calculated = False
        self.result = None

    def _after_change(self, message, select=None):
        self._invalidate_results()
        self.dirty = True
        self._refresh(select)
        self._message(message)

    def _confirm_discard(self):
        if not self.dirty or bridge.count() == 0:
            return True
        answer = messagebox.askyesnocancel("Unsaved changes", "Save your changes first?",
                                           parent=self.root)
        if answer is None:
            return False
        return self.save_session() if answer else True

    def _refresh(self, select=None):
        rows = bridge.operations()
        self.table.refresh(rows, self.calculated, select)
        self.summary.show_summary(rows, self.calculated, self.result)
        if self.calculated and self.result is not None:
            self.card_interest.set_value(fmt_dinar(self.result.interest))
            self.card_commission.set_value(fmt_dinar(self.result.commission))
            self.card_cpfd.set_value(fmt_dinar(self.result.cpfd))
            self.card_agios.set_value(fmt_dinar(self.result.total_agios),
                                      negative=self.result.total_agios > 0)
        else:
            for card in (self.card_interest, self.card_commission, self.card_cpfd, self.card_agios):
                card.set_value("-")
        self.status.set_count(self.table.shown, len(rows))
        self.status.set_calculated(self.calculated)
        self._update_title()

    def _update_title(self):
        name = os.path.basename(self.file_path) if self.file_path else "Untitled session"
        self.root.title(f"{name}{'*' if self.dirty else ''} - {APP_TITLE}")

    def _message(self, text):
        self.status.set_message(text)