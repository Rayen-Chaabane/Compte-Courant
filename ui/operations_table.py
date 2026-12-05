"""The operations table: sortable headings, search filter, striped rows, right-click menu."""
import tkinter as tk
from tkinter import ttk

from utils import fmt_money

# (column id, heading, width, alignment, key of the value in the operation dict)
COLUMNS = (
    ("label", "Label", 120, "w", "label"),
    ("dop", "Date operation", 105, "center", "date_ope"),
    ("dval", "Date valeur", 105, "center", "date_val"),
    ("amount", "Amount", 100, "e", "amount"),
    ("solde", "Solde", 100, "e", "solde"),
    ("nj", "Nj", 45, "center", "nj"),
    ("id", "Id", 90, "e", "Id"),
    ("cd", "CD", 90, "e", "CD"),
)


class OperationTable(ttk.Frame):
    def __init__(self, parent, on_edit, on_duplicate, on_delete):
        super().__init__(parent)
        self.on_edit, self.on_duplicate, self.on_delete = on_edit, on_duplicate, on_delete
        self.query = ""                 # text typed in the search box
        self.sort_key = None            # which operation field we sort on (None = natural order)
        self.sort_reverse = False
        self.shown = 0                  # how many rows are visible after filtering
        self._rows = []
        self._calculated = False

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(self, columns=[c[0] for c in COLUMNS], show="headings",
                                 selectmode="browse", height=9)
        for column_id, title, width, anchor, key in COLUMNS:
            self.tree.heading(column_id, text=title, anchor=anchor,
                              command=lambda k=key: self.sort_by(k))
            self.tree.column(column_id, width=width, minwidth=40, anchor=anchor,
                             stretch=(column_id == "label"))
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # right-click menu
        self.menu = tk.Menu(self, tearoff=False)
        self.menu.add_command(label="Edit...", command=lambda: self._run(self.on_edit))
        self.menu.add_command(label="Duplicate", command=lambda: self._run(self.on_duplicate))
        self.menu.add_separator()
        self.menu.add_command(label="Delete", command=lambda: self._run(self.on_delete))

        right_click = "<Button-2>" if self.tk.call("tk", "windowingsystem") == "aqua" else "<Button-3>"
        self.tree.bind(right_click, self._popup_menu)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Return>", lambda e: None if e.state & 0x4 else self._run(self.on_edit))
        self.tree.bind("<Delete>", lambda e: self._run(self.on_delete))

    # ---------- colors (called at start-up and whenever the theme changes) ----------
    def apply_palette(self, p):
        self.tree.tag_configure("even", background=p["card"])
        self.tree.tag_configure("odd", background=p["stripe"])
        self.tree.tag_configure("debit", foreground=p["negative"])     # red text for debits
        self.menu.configure(bg=p["card"], fg=p["text"], activebackground=p["selected"],
                            activeforeground=p["text"], bd=0)

    # ---------- showing the data ----------
    def refresh(self, rows, calculated, select=None):
        """Redraw. The iid of each row is its index in the list, so we always know which one it is."""
        self._rows, self._calculated = rows, calculated
        wanted = select if select is not None else self.selected_index()
        self.tree.delete(*self.tree.get_children())
        self.shown = 0
        for index, op in self._visible_rows():
            tags = ["odd" if self.shown % 2 else "even"]
            if op["amount"] < 0:
                tags.append("debit")
            self.tree.insert("", "end", iid=str(index), values=self._values(op), tags=tags)
            self.shown += 1
        if wanted is not None and self.tree.exists(str(wanted)):
            self.tree.selection_set(str(wanted))
            self.tree.see(str(wanted))

    def _values(self, op):
        if not self._calculated:               # before Calculate: only what the user typed
            return (op["label"], op["date_ope"], "", fmt_money(op["amount"]), "", "", "", "")
        return (op["label"], op["date_ope"], op.get("date_val", ""), fmt_money(op["amount"]),
                fmt_money(op.get("solde")), op.get("nj", ""),
                fmt_money(op.get("Id")), fmt_money(op.get("CD")))

    def _visible_rows(self):
        items = list(enumerate(self._rows))
        if self.query:
            items = [(i, op) for i, op in items if self.query in self._search_text(op)]
        if self.sort_key:
            items.sort(key=lambda pair: self._sort_value(pair[1]), reverse=self.sort_reverse)
        return items

    @staticmethod
    def _search_text(op):
        return f"{op['label']} {op['date_ope']} {op['amount']}".lower()

    def _sort_value(self, op):
        value = op.get(self.sort_key)
        if isinstance(value, str):
            value = value.lower()
        # (False, 0) sorts before (True, value): rows without a value (not calculated) go first
        return (value is not None, value if value is not None else 0)

    # ---------- search and sort ----------
    def set_filter(self, text):
        self.query = text.strip().lower()
        self.refresh(self._rows, self._calculated)

    def sort_by(self, key):
        """Click 1: ascending. Click 2: descending. Click 3: back to the natural order."""
        if self.sort_key != key:
            self.sort_key, self.sort_reverse = key, False
        elif not self.sort_reverse:
            self.sort_reverse = True
        else:
            self.sort_key, self.sort_reverse = None, False
        for column_id, title, _width, _anchor, column_key in COLUMNS:
            arrow = ""
            if column_key == self.sort_key:
                arrow = "  \u25BC" if self.sort_reverse else "  \u25B2"
            self.tree.heading(column_id, text=title + arrow)
        self.refresh(self._rows, self._calculated)

    # ---------- selection and mouse ----------
    def selected_index(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def _run(self, callback):
        index = self.selected_index()
        if index is not None:
            callback(index)

    def _on_double_click(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            self.on_edit(int(row))

    def _popup_menu(self, event):
        row = self.tree.identify_row(event.y)
        if not row:
            return
        self.tree.selection_set(row)
        self.tree.focus(row)
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()
