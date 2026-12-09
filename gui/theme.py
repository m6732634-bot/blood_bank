"""Shared colors / fonts so every member's pages look the same.
Colors were sampled from the team's dashboard screenshot (navy sidebar, red accent, light page)."""

BG = "#F3F6FB"            # page background
CARD = "#FFFFFF"          # cards / forms
TEXT = "#17324D"          # main text (same navy as the sidebar)
MUTED = "#68727B"         # secondary text
PRIMARY = "#C83E4D"       # red: active sidebar item, buttons, main accent
PRIMARY_DARK = "#A8303E"  # pressed / hover red
PRIMARY_LIGHT = "#F8E8EA" # soft red (selected rows, active tab, light buttons)
NAVY = "#17324D"          # sidebar / dark buttons
TEAL = "#21675D"          # green-teal (stat numbers, OK bars)
BORDER = "#DDE3EA"
GREEN = "#21675D"
ORANGE = "#A57022"
BLUE = "#2F6A9E"

# --- sidebar colors (the person who owns main/sidebar uses these; don't hardcode colors in sidebar.py) ---
SIDEBAR_BG = NAVY            # sidebar background
SIDEBAR_TEXT = "#C9D3DE"     # normal item text
SIDEBAR_HOVER = "#24456A"    # item under the mouse
SIDEBAR_ACTIVE = PRIMARY     # open page item background
SIDEBAR_ACTIVE_TEXT = "#FFFFFF"
LOGO_ACCENT = "#FF7A88"      # the word BANK in the logo

FONT = "Segoe UI"
F_TITLE = (FONT, 18, "bold")
F_H2 = (FONT, 12, "bold")
F_BODY = (FONT, 10)
F_SMALL = (FONT, 9)
F_BIG = (FONT, 24, "bold")

BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
STATUS_COLORS = {
    "Pending": ORANGE,
    "Approved": BLUE,
    "Completed": GREEN,
    "Rejected": PRIMARY,
    "Cancelled": MUTED,
}

import tkinter as tk

# Dashboard settings
F_STAT = F_BIG
SUCCESS = GREEN
WARNING = ORANGE
DANGER = PRIMARY
LOW_STOCK_LIMIT = 5

def label(parent, text, style="body", bg=None):
    styles = {
        "body": (F_BODY, TEXT),
        "small": (F_SMALL, MUTED),
        "muted": (F_SMALL, MUTED),
        "h2": (F_H2, TEXT),
        "title": (F_TITLE, TEXT),
    }
    font, color = styles.get(style, (F_BODY, TEXT))
    return tk.Label(
        parent, text=text,
        bg=bg if bg is not None else CARD,
        fg=color, font=font, anchor="w"
    )

def card(parent):
    return tk.Frame(
        parent, bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1
    )

def button(parent, text, command, kind="primary"):
    if kind == "secondary":
        bg_color, fg_color = CARD, TEXT
        active_bg = BG
    else:
        bg_color, fg_color = PRIMARY, "#FFFFFF"
        active_bg = PRIMARY_DARK

    return tk.Button(
        parent, text=text, command=command,
        bg=bg_color, fg=fg_color,
        activebackground=active_bg,
        activeforeground=fg_color,
        font=F_BODY, relief="flat",
        bd=0, cursor="hand2", padx=14, pady=6
    )

def stock_color(number):
    if number <= 0:
        return DANGER
    elif number < LOW_STOCK_LIMIT:
        return WARNING
    return SUCCESS

def setup_styles(root):
    root.option_add("*Font", F_BODY)

import tkinter as tk

# Dashboard settings
F_STAT = F_BIG
SUCCESS = GREEN
WARNING = ORANGE
DANGER = PRIMARY
LOW_STOCK_LIMIT = 5

def label(parent, text, style="body", bg=None):
    styles = {
        "body": (F_BODY, TEXT),
        "small": (F_SMALL, MUTED),
        "muted": (F_SMALL, MUTED),
        "h2": (F_H2, TEXT),
        "title": (F_TITLE, TEXT),
    }
    font, color = styles.get(style, (F_BODY, TEXT))
    return tk.Label(
        parent, text=text,
        bg=bg if bg is not None else CARD,
        fg=color, font=font, anchor="w"
    )

def card(parent):
    return tk.Frame(
        parent, bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1
    )

def button(parent, text, command, kind="primary"):
    if kind == "secondary":
        bg_color, fg_color = CARD, TEXT
        active_bg = BG
    else:
        bg_color, fg_color = PRIMARY, "#FFFFFF"
        active_bg = PRIMARY_DARK

    return tk.Button(
        parent, text=text, command=command,
        bg=bg_color, fg=fg_color,
        activebackground=active_bg,
        activeforeground=fg_color,
        font=F_BODY, relief="flat",
        bd=0, cursor="hand2", padx=14, pady=6
    )

def stock_color(number):
    if number <= 0:
        return DANGER
    elif number < LOW_STOCK_LIMIT:
        return WARNING
    return SUCCESS

def setup_styles(root):
    root.option_add("*Font", F_BODY)
