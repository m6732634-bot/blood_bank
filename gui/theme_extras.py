"""Extra theme helpers - theme.py itself is NOT modified.

dashboard_page.py and requests_page.py use a few helpers that the team's theme.py does not have
(T.label, T.card, T.button, T.setup_styles, T.stock_color, T.SUCCESS, T.WARNING, T.DANGER, T.F_STAT).
Importing this file adds them to the `theme` module, only if they are missing,
so anything you later add to theme.py itself always wins.

    import theme_extras      # once, before the pages are used (main.py does it)
"""
import tkinter as tk
from tkinter import ttk

import theme as T

LOW_STOCK_LIMIT = 5       # keep equal to dashboard_data.LOW_STOCK_LIMIT and stock_page.LOW_STOCK_THRESHOLD

_LABEL_KINDS = {          # kind -> (text color, font)
    "body": (T.TEXT, T.F_BODY),
    "muted": (T.MUTED, T.F_BODY),
    "small": (T.MUTED, T.F_SMALL),
    "h2": (T.TEXT, T.F_H2),
    "title": (T.TEXT, T.F_TITLE),
}


def stock_color(n):
    """Bar / number color for a blood type that has n valid units."""
    if n <= 0:
        return T.DANGER
    return T.WARNING if n < LOW_STOCK_LIMIT else T.SUCCESS


def label(parent, text="", kind="body", bg=T.CARD, **kw):
    """tk.Label in one of the standard looks (body | muted | small | h2 | title)."""
    fg, font = _LABEL_KINDS.get(kind, _LABEL_KINDS["body"])
    kw.setdefault("anchor", "w")
    return tk.Label(parent, text=text, bg=bg, fg=fg, font=font, **kw)


def card(parent):
    """White panel with a thin border."""
    return tk.Frame(parent, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)


def button(parent, text, command, kind="primary"):
    """Flat button: kind = primary (red) | secondary (light grey)."""
    primary = kind == "primary"
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0, cursor="hand2",
                     font=(T.FONT, 10, "bold"), padx=18, pady=8,
                     bg=T.PRIMARY if primary else "#EEF2F6", fg="white" if primary else T.TEXT,
                     activebackground=T.PRIMARY_DARK if primary else "#DDE4EA",
                     activeforeground="white" if primary else T.TEXT)


def setup_styles(root):
    """ttk look for the whole app (tabs, tables, buttons). main.py calls it once."""
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("TFrame", background=T.CARD)
    s.configure("TLabel", background=T.CARD, foreground=T.TEXT, font=T.F_BODY)
    s.configure("TCheckbutton", background=T.CARD, foreground=T.TEXT, font=T.F_BODY)
    s.configure("TNotebook", background=T.CARD, borderwidth=0)
    s.configure("TNotebook.Tab", padding=(14, 8), font=T.F_BODY, background="#F4F7F9", foreground=T.MUTED)
    s.map("TNotebook.Tab", background=[("selected", T.PRIMARY_LIGHT)], foreground=[("selected", T.PRIMARY)])
    s.configure("TButton", background=T.PRIMARY, foreground="white", font=(T.FONT, 10, "bold"),
                padding=8, borderwidth=0)
    s.map("TButton", background=[("active", T.PRIMARY_DARK)])
    s.configure("Treeview", rowheight=28, font=T.F_BODY, background=T.CARD, fieldbackground=T.CARD,
                foreground=T.TEXT, bordercolor=T.BORDER)
    s.configure("Treeview.Heading", font=(T.FONT, 10, "bold"), background="#F4F7F9",
                foreground=T.TEXT, relief="flat")
    s.map("Treeview", background=[("selected", T.PRIMARY_LIGHT)], foreground=[("selected", T.PRIMARY)])


_EXTRAS = {
    "SUCCESS": "#2E8B57",        # green  : stock is OK
    "WARNING": "#E08A1E",        # orange : low stock / expiring soon
    "DANGER": T.PRIMARY,         # red    : empty stock / urgent / errors
    "F_STAT": (T.FONT, 26, "bold"),
    "LOW_STOCK_LIMIT": LOW_STOCK_LIMIT,
    "stock_color": stock_color,
    "label": label,
    "card": card,
    "button": button,
    "setup_styles": setup_styles,
}
for _name, _value in _EXTRAS.items():
    if not hasattr(T, _name):
        setattr(T, _name, _value)
