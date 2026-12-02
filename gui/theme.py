"""Shared colors / fonts so every member's pages look the same.
Palette follows the agreed design: navy sidebar, red accents, light background."""

BG = "#F2F5FA"            # app background (very light blue-gray)
CARD = "#FFFFFF"          # cards / forms
TEXT = "#1B2A4A"          # main text (dark navy)
MUTED = "#6B7A90"         # secondary text
PRIMARY = "#D3202E"       # blood red (buttons, active items)
PRIMARY_DARK = "#A8141F"  # pressed / hover red
PRIMARY_LIGHT = "#FCE9EB" # soft red (selected rows, active tab)
NAVY = "#14284B"          # sidebar / dark surfaces
TEAL = "#19C7C0"
BORDER = "#E3E8F0"
GREEN = "#1E9E5A"
ORANGE = "#F5A524"
BLUE = "#2F6FED"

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
