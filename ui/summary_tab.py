import math
import tkinter as tk
from decimal import Decimal
from tkinter import ttk

from ui.theme import FONT
from ui.widgets import ResultCard
from utils import fmt_dinar, fmt_money

CARDS = (
    ("count", "Operations"), ("credits", "Total credits"), ("debits", "Total debits"),
    ("net", "Net movement"), ("final", "Final balance"), ("lowest", "Lowest balance"),
    ("interest", "Debit interest (Id)"), ("commission", "Movement commission (CD)"), ("cpfd", "CPFD"),
    ("agios", "Total Agios (Id + CD + CPFD)"), ("real_cost", "Real overdraft cost"),
    ("nd_status", "Overdrawn"),
)


def nice_ticks(low, high, target=5):
    if high <= low:
        return [low - 1, low, low + 1]
    raw_step = (high - low) / target
    magnitude = 10 ** math.floor(math.log10(raw_step))
    step = magnitude
    for multiple in (1, 2, 2.5, 5, 10):
        step = multiple * magnitude
        if raw_step <= step:
            break
    first = math.floor(low / step) * step
    ticks, value = [], first
    while value <= high + step / 2:
        ticks.append(round(value, 10))
        value += step
    if ticks[-1] < high:
        ticks.append(round(ticks[-1] + step, 10))
    return ticks


class BalanceChart(tk.Canvas):
    """Line chart of the balance (solde) after each operation."""

    def __init__(self, parent):
        super().__init__(parent, height=240, highlightthickness=1, bd=0)
        self.points = []
        self.palette = None
        self.bind("<Configure>", lambda event: self.redraw())

    def set_points(self, points):
        self.points = points
        self.redraw()

    def apply_palette(self, p):
        self.palette = p
        self.configure(bg=p["card"], highlightbackground=p["border"], highlightcolor=p["border"])
        self.redraw()

    def redraw(self):
        self.delete("all")
        p = self.palette
        width, height = self.winfo_width(), self.winfo_height()
        if p is None or width < 120 or height < 120:
            return
        self.create_text(18, 16, text="Balance after each operation", anchor="w",
                         fill=p["title"], font=(FONT, 11, "bold"))
        if not self.points:
            self.create_text(width / 2, height / 2, fill=p["muted"], font=(FONT, 10),
                             text="Press Calculate to see the balance curve.")
            return

        left, right, top, bottom = 84, width - 28, 42, height - 36
        values = [value for _day, value in self.points]
        ticks = nice_ticks(min(values + [0.0]), max(values + [0.0]))
        low, high = ticks[0], ticks[-1]
        places = 0 if (ticks[1] - ticks[0]) >= 1 else 2

        def y_of(value):
            return bottom - (value - low) / (high - low) * (bottom - top)

        def x_of(i):
            if len(self.points) == 1:
                return (left + right) / 2
            return left + i * (right - left) / (len(self.points) - 1)

        for tick in ticks:
            self.create_line(left, y_of(tick), right, y_of(tick), fill=p["grid"])
            self.create_text(left - 10, y_of(tick), text=fmt_money(tick, places), anchor="e",
                             fill=p["muted"], font=(FONT, 9))
        zero_y = y_of(0)
        self.create_line(left, zero_y, right, zero_y, fill=p["muted"], dash=(4, 3))

        coords = [(x_of(i), y_of(value)) for i, (_day, value) in enumerate(self.points)]
        if len(coords) > 1:
            flat = [number for point in coords for number in point]
            self.create_polygon(flat + [coords[-1][0], zero_y, coords[0][0], zero_y],
                                fill=p["chart_fill"], outline="")
            self.create_line(*flat, fill=p["title"], width=2)
        for (x, y), (_day, value) in zip(coords, self.points):
            self.create_oval(x - 4, y - 4, x + 4, y + 4, width=2, outline=p["card"],
                             fill=p["negative"] if value < 0 else p["title"])

        step = max(1, math.ceil(len(self.points) / 8))
        for i in range(0, len(self.points), step):
            self.create_text(x_of(i), bottom + 18, fill=p["muted"], font=(FONT, 9),
                             text=self.points[i][0].strftime("%d/%m/%y"))


class SummaryTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=20)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Summary", style="Title.TLabel").grid(row=0, column=0, sticky="w")

        grid = ttk.Frame(self)
        grid.grid(row=1, column=0, sticky="ew", pady=(10, 14))
        for column in range(3):
            grid.columnconfigure(column, weight=1, uniform="summary")
        self.cards = {}
        for i, (key, caption) in enumerate(CARDS):
            card = ResultCard(grid, caption)
            card.grid(row=i // 3, column=i % 3, sticky="ew", pady=5,
                      padx=(0 if i % 3 == 0 else 6, 0 if i % 3 == 2 else 6))
            self.cards[key] = card

        self.chart = BalanceChart(self)
        self.chart.grid(row=2, column=0, sticky="nsew")

    def apply_palette(self, p):
        self.chart.apply_palette(p)

    def show_summary(self, rows, calculated, result):
        zero = Decimal(0)
        credits = sum((op["amount"] for op in rows if op["amount"] > 0), zero)
        debits = sum((op["amount"] for op in rows if op["amount"] < 0), zero)
        net = credits + debits
        self.cards["count"].set_value(str(len(rows)))
        self.cards["credits"].set_value(fmt_dinar(credits))
        self.cards["debits"].set_value(fmt_dinar(debits), negative=debits < 0)
        self.cards["net"].set_value(fmt_dinar(net), negative=net < 0)

        balances = [op["solde"] for op in rows if calculated and op.get("solde") is not None]
        final = balances[-1] if balances else None
        lowest = min(balances) if balances else None
        self.cards["final"].set_value(fmt_dinar(final), negative=final is not None and final < 0)
        self.cards["lowest"].set_value(fmt_dinar(lowest), negative=lowest is not None and lowest < 0)

        if calculated and result is not None:
            self.cards["interest"].set_value(fmt_dinar(result.interest))
            self.cards["commission"].set_value(fmt_dinar(result.commission))
            self.cards["cpfd"].set_value(fmt_dinar(result.cpfd))
            self.cards["agios"].set_value(fmt_dinar(result.total_agios), negative=result.total_agios > 0)
            self.cards["real_cost"].set_value(f"{result.real_cost:.4f}%")
            overdrawn_days = sum(op.get("nj", 0) for op in rows if op.get("solde", zero) < 0)
            self.cards["nd_status"].set_value(f"{overdrawn_days} day(s)", negative=overdrawn_days > 0)
        else:
            for key in ("interest", "commission", "cpfd", "agios", "real_cost", "nd_status"):
                self.cards[key].set_value("-")

        if balances:
            self.chart.set_points([(op["date_ope"], float(op["solde"]))
                                   for op in rows if op.get("solde") is not None])
        else:
            self.chart.set_points([])