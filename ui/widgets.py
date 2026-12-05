import tkinter as tk
from tkinter import ttk

from ui.theme import FONT


class Tooltip:

    def __init__(self, widget, text, delay=450):
        self.widget, self.text, self.delay = widget, text, delay
        self._job = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._job = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._job is not None:
            self.widget.after_cancel(self._job)
            self._job = None

    def _show(self):
        if self._tip is not None:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self._tip = tk.Toplevel(self.widget)
        self._tip.wm_overrideredirect(True)            
        self._tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self._tip, text=self.text, bg="#222B36", fg="#FFFFFF", font=(FONT, 9),
                 padx=8, pady=4, justify="left", wraplength=260).pack()

    def _hide(self, _event=None):
        self._cancel()
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None


class LabeledEntry(ttk.Frame):
    """Caption on top, text box below, and a red message under it when the value is wrong.

    `parser` is one of the parse_* functions from utils.py. validate() returns the parsed
    value, or None after showing the error. (None means "invalid", so test with `is None`.)
    """

    def __init__(self, parent, caption, parser=None, hint=None, width=16):
        super().__init__(parent, style="Card.TFrame")
        self.parser = parser
        self.columnconfigure(0, weight=1)
        ttk.Label(self, text=caption, style="Card.TLabel").grid(row=0, column=0, sticky="w")
        self.entry = ttk.Entry(self, width=width)
        self.entry.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        self.error_label = ttk.Label(self, text="", style="Error.TLabel")
        self.error_label.grid(row=2, column=0, sticky="w", pady=(2, 4))
        self.entry.bind("<FocusOut>", self._on_focus_out, add="+")
        self.entry.bind("<Key>", self._clear_error, add="+")
        if hint:
            Tooltip(self.entry, hint)

    # ----- reading / writing -----
    def text(self):
        return self.entry.get()

    def set_text(self, value):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, value)
        self._clear_error()

    def clear(self):
        self.set_text("")

    def focus_entry(self):
        self.entry.focus_set()

    def bind_return(self, callback):
        self.entry.bind("<Return>", callback)

    # ----- validation -----
    def validate(self):
        try:
            value = self.parser(self.entry.get()) if self.parser else self.entry.get().strip()
        except ValueError as error:
            self.entry.configure(style="Invalid.TEntry")
            self.error_label.configure(text=str(error))
            return None
        self._clear_error()
        return value

    def _on_focus_out(self, _event=None):
        if self.entry.get().strip():          
            self.validate()

    def _clear_error(self, _event=None):
        self.entry.configure(style="TEntry")
        self.error_label.configure(text="")


class ResultCard(ttk.Frame):
    """Grey caption on top, big bold value below, thin colored stripe on the left."""

    def __init__(self, parent, caption):
        super().__init__(parent, style="Border.TFrame", padding=1)    
        inner = ttk.Frame(self, style="Card.TFrame")
        inner.pack(fill="both", expand=True)
        ttk.Frame(inner, style="Accent.TFrame", width=5).pack(side="left", fill="y")
        body = ttk.Frame(inner, style="Card.TFrame", padding=(14, 10))
        body.pack(side="left", fill="both", expand=True)
        ttk.Label(body, text=caption, style="CardMuted.TLabel").pack(anchor="w")
        self.value_label = ttk.Label(body, text="-", style="CardValue.TLabel")
        self.value_label.pack(anchor="w")

    def set_value(self, text, negative=False):
        style = "CardNegative.TLabel" if negative else "CardValue.TLabel"
        self.value_label.configure(text=text, style=style)


class StatusBar(ttk.Frame):
    """Bottom bar: last message on the left, counters on the right."""

    def __init__(self, parent):
        super().__init__(parent, style="Status.TFrame", padding=(16, 6))
        self.message_label = ttk.Label(self, style="Status.TLabel")
        self.message_label.pack(side="left")
        self.calc_label = ttk.Label(self, style="Status.TLabel")
        self.calc_label.pack(side="right")
        self.count_label = ttk.Label(self, style="Status.TLabel")
        self.count_label.pack(side="right", padx=(0, 18))

    def set_message(self, text):
        self.message_label.configure(text=text)

    def set_count(self, shown, total):
        noun = "operation" if total == 1 else "operations"
        text = f"{total} {noun}" if shown == total else f"{shown} of {total} {noun} shown"
        self.count_label.configure(text=text)

    def set_calculated(self, calculated):
        self.calc_label.configure(text="Results up to date" if calculated else "Not calculated yet")
