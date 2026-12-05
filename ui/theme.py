"""Colors, fonts and the ttk style sheet. Two palettes: light and dark.

To change the look of the whole app, edit the dictionaries below.
A "style" is a named look ("Primary.TButton"); a widget uses it with style="Primary.TButton".
"""
from tkinter import ttk

FONT = "Segoe UI"

LIGHT = {
    "bg": "#F3F5F8", "card": "#FFFFFF", "border": "#D5DBE3",
    "text": "#1B2430", "muted": "#6B7785", "title": "#1F3A5F",
    "primary": "#1F3A5F", "primary_hover": "#2C5282", "accent": "#2B7A9B",
    "header_bg": "#1F3A5F", "header_fg": "#FFFFFF", "header_sub": "#B9C8DC",
    "negative": "#B03A2E", "danger": "#C0392B",
    "stripe": "#F6F8FB", "selected": "#D6E6F2", "entry_bg": "#FFFFFF",
    "button_alt": "#E4E9F0", "button_alt_hover": "#D3DBE6", "status_bg": "#E4E9F0",
    "chart_fill": "#DCE9F5", "grid": "#E6EAF0",
}

DARK = {
    "bg": "#12171E", "card": "#1B222C", "border": "#2E3846",
    "text": "#E6EBF2", "muted": "#8A97A8", "title": "#8DB9EA",
    "primary": "#2F6DB5", "primary_hover": "#3C80CB", "accent": "#5AB0D0",
    "header_bg": "#0E2238", "header_fg": "#FFFFFF", "header_sub": "#9DB3CE",
    "negative": "#FF7B6E", "danger": "#FF6B5E",
    "stripe": "#1F2733", "selected": "#2A4663", "entry_bg": "#10151B",
    "button_alt": "#2A3341", "button_alt_hover": "#364255", "status_bg": "#1B222C",
    "chart_fill": "#223A55", "grid": "#27303C",
}

THEMES = {"light": LIGHT, "dark": DARK}


def apply_theme(root, name):
    """Configure every ttk style for the chosen palette. Returns the palette (a dict)."""
    p = THEMES.get(name, LIGHT)
    s = ttk.Style(root)
    s.theme_use("clam")          # "clam" lets us change colors; the default Windows theme does not
    s.configure(".", font=(FONT, 10), background=p["bg"], foreground=p["text"])

    # Frames
    for style, color in (("TFrame", "bg"), ("Card.TFrame", "card"), ("Border.TFrame", "border"),
                         ("Header.TFrame", "header_bg"), ("Accent.TFrame", "primary"),
                         ("Status.TFrame", "status_bg")):
        s.configure(style, background=p[color])

    # Labels: (style, background, text color, font)
    labels = (
        ("TLabel", "bg", "text", (FONT, 10)),
        ("Title.TLabel", "bg", "title", (FONT, 13, "bold")),
        ("Card.TLabel", "card", "text", (FONT, 10)),
        ("CardMuted.TLabel", "card", "muted", (FONT, 9)),
        ("CardValue.TLabel", "card", "title", (FONT, 17, "bold")),
        ("CardNegative.TLabel", "card", "negative", (FONT, 17, "bold")),
        ("Error.TLabel", "card", "danger", (FONT, 8)),
        ("HeaderTitle.TLabel", "header_bg", "header_fg", (FONT, 20, "bold")),
        ("HeaderSub.TLabel", "header_bg", "header_sub", (FONT, 10)),
        ("Status.TLabel", "status_bg", "muted", (FONT, 9)),
    )
    for style, bg, fg, font in labels:
        s.configure(style, background=p[bg], foreground=p[fg], font=font)

    # Cards (the boxes around a group of fields)
    s.configure("Card.TLabelframe", background=p["card"], bordercolor=p["border"],
                borderwidth=1, relief="solid")
    s.configure("Card.TLabelframe.Label", background=p["card"], foreground=p["title"],
                font=(FONT, 11, "bold"))

    # Text boxes: thin border, blue when focused, red when the value is invalid
    for style, border in (("TEntry", p["border"]), ("Invalid.TEntry", p["danger"])):
        s.configure(style, padding=5, fieldbackground=p["entry_bg"], foreground=p["text"],
                    insertcolor=p["text"], bordercolor=border, lightcolor=border, darkcolor=border)
    for style, focus in (("TEntry", p["accent"]), ("Invalid.TEntry", p["danger"])):
        s.map(style, bordercolor=[("focus", focus)], lightcolor=[("focus", focus)],
              darkcolor=[("focus", focus)])

    # Buttons: one strong (main action), one quiet (secondary action)
    s.configure("Primary.TButton", font=(FONT, 10, "bold"), background=p["primary"],
                foreground="#FFFFFF", padding=(18, 8), borderwidth=0, focusthickness=0)
    s.map("Primary.TButton", background=[("active", p["primary_hover"]), ("pressed", p["primary"])])
    s.configure("Secondary.TButton", font=(FONT, 10), background=p["button_alt"],
                foreground=p["title"], padding=(14, 7), borderwidth=0, focusthickness=0)
    s.map("Secondary.TButton", background=[("active", p["button_alt_hover"])])

    # Tabs
    s.configure("TNotebook", background=p["bg"], borderwidth=0, tabmargins=(0, 4, 0, 0))
    s.configure("TNotebook.Tab", font=(FONT, 10), padding=(18, 8), background=p["button_alt"],
                foreground=p["muted"], borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", p["card"])],
          foreground=[("selected", p["title"])])

    # Table
    s.configure("Treeview", font=(FONT, 10), rowheight=28, background=p["card"],
                fieldbackground=p["card"], foreground=p["text"], bordercolor=p["border"],
                borderwidth=1)
    s.map("Treeview", background=[("selected", p["selected"])],
          foreground=[("selected", p["text"])])
    s.configure("Treeview.Heading", font=(FONT, 10, "bold"), background=p["header_bg"],
                foreground=p["header_fg"], padding=7, relief="flat",
                bordercolor=p["header_bg"], lightcolor=p["header_bg"], darkcolor=p["header_bg"])
    s.map("Treeview.Heading", background=[("active", p["primary_hover"])])
    s.configure("Vertical.TScrollbar", background=p["button_alt_hover"], troughcolor=p["bg"],
                bordercolor=p["bg"], arrowcolor=p["title"])
    return p
