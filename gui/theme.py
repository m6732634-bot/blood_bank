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
