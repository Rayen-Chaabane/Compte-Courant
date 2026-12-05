"""The History tab: per-user calculation history stored in SQLite."""
from tkinter import messagebox, ttk

from utils import fmt_money

COLUMNS = (
    ("saved_at", "Saved at", 145, "center"),
    ("title", "Session", 160, "w"),
    ("close_date", "Closing date", 95, "center"),
    ("op_count", "Ops", 50, "center"),
    ("interest", "Interest (DT)", 95, "e"),
    ("commission", "Comm. (DT)", 95, "e"),
    ("cpfd", "CPFD (DT)", 90, "e"),
    ("total_agios", "Total Agios", 105, "e"),
    ("real_cost", "Real Cost %", 90, "e"),
)


class HistoryTab(ttk.Frame):
    def __init__(self, parent, on_load, on_delete, on_refresh):
        super().__init__(parent, padding=20)
        self.on_load = on_load
        self.on_delete = on_delete
        self.on_refresh = on_refresh

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        bar = ttk.Frame(self)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.title_label = ttk.Label(bar, text="Calculation History", style="Title.TLabel")
        self.title_label.pack(side="left")

        ttk.Button(bar, text="Delete", style="Secondary.TButton",
                   command=self._handle_delete).pack(side="right")
        ttk.Button(bar, text="Refresh", style="Secondary.TButton",
                   command=self.on_refresh).pack(side="right", padx=(0, 8))
        ttk.Button(bar, text="Load into Workspace", style="Primary.TButton",
                   command=self._handle_load).pack(side="right", padx=(0, 8))

        table_frame = ttk.Frame(self)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            table_frame,
            columns=[c[0] for c in COLUMNS],
            show="headings",
            selectmode="browse",
        )
        for col_id, heading, width, anchor in COLUMNS:
            self.tree.heading(col_id, text=heading, anchor=anchor)
            self.tree.column(col_id, width=width, minwidth=45, anchor=anchor,
                             stretch=(col_id == "title"))

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<Double-1>", lambda _e: self._handle_load())
        self.tree.bind("<Delete>", lambda _e: self._handle_delete())

        self.note_label = ttk.Label(self, text="", style="CardMuted.TLabel")
        self.note_label.grid(row=2, column=0, sticky="w", pady=(8, 0))

    def apply_palette(self, p):
        self.tree.tag_configure("even", background=p["card"])
        self.tree.tag_configure("odd", background=p["stripe"])

    def refresh(self, records, user):
        self.tree.delete(*self.tree.get_children())
        if user is None:
            self.title_label.configure(text="Calculation History (Guest mode)")
            self.note_label.configure(text="Sign in from the Account menu to save and view your calculation history.")
            return

        self.title_label.configure(text=f"Calculation History — {user['username']}")
        for idx, rec in enumerate(records):
            tag = "odd" if idx % 2 else "even"
            self.tree.insert(
                "",
                "end",
                iid=str(rec["id"]),
                tags=(tag,),
                values=(
                    rec["saved_at"],
                    rec["title"],
                    rec["close_date"],
                    rec["op_count"],
                    fmt_money(rec["interest"]),
                    fmt_money(rec["commission"]),
                    fmt_money(rec["cpfd"]),
                    fmt_money(rec["total_agios"]),
                    f"{rec['real_cost']:.4f}%",
                ),
            )
        count = len(records)
        self.note_label.configure(
            text=f"{count} saved calculation(s). Double-click any row to load it into the workspace."
            if count else "No calculations saved yet. Press Calculate to automatically save one."
        )

    def _selected_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _handle_load(self):
        calc_id = self._selected_id()
        if calc_id is not None:
            self.on_load(calc_id)

    def _handle_delete(self):
        calc_id = self._selected_id()
        if calc_id is None:
            return
        if messagebox.askyesno("Delete record", "Remove this calculation from your history?", parent=self):
            self.on_delete(calc_id)