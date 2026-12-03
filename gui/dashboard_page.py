"""Dashboard page (Member 4).

Plugs into main.py:  "Dashboard": ("dashboard_page", "DashboardPage")

    DashboardPage(parent, app)   -> a tk.Frame
    page.refresh()               -> re-reads the database (main.py calls it every time the page opens)

Layout:
    [Total Donors] [Blood Units] [Requests] [Low Stock]
    [ Blood Stock Overview (bars) ]   [ Alerts          ]
                                      [ Recent Activity ]
All numbers come from dashboard_data.load_snapshot() - this file only draws them.
"""
import tkinter as tk
from datetime import datetime

import theme as T
from dashboard_data import load_snapshot, LOW_STOCK_LIMIT


# ------------------------------------------------------------------
# Small building blocks
# ------------------------------------------------------------------
class StatCard(tk.Frame):
    """One big number with a title and a small note under it."""

    def __init__(self, parent, title, accent):
        super().__init__(parent, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
        tk.Frame(self, bg=accent, height=4).pack(fill="x")
        T.label(self, title, "muted").pack(fill="x", padx=16, pady=(12, 0))
        self.value = tk.Label(self, text="-", bg=T.CARD, fg=accent, font=T.F_STAT, anchor="w")
        self.value.pack(fill="x", padx=16)
        self.note = T.label(self, "", "small")
        self.note.pack(fill="x", padx=16, pady=(0, 12))

    def set(self, value, note="", note_color=T.MUTED):
        self.value.config(text=str(value))
        self.note.config(text=note, fg=note_color)


def make_panel(parent, title):
    """White card with a title row. Returns (card, body_frame)."""
    outer = T.card(parent)
    T.label(outer, title, "h2").pack(fill="x", padx=16, pady=(14, 8))
    tk.Frame(outer, bg=T.BORDER, height=1).pack(fill="x", padx=16)
    body = tk.Frame(outer, bg=T.CARD)
    body.pack(fill="both", expand=True, padx=16, pady=(8, 12))
    return outer, body


class StockBars(tk.Canvas):
    """One horizontal bar per blood type. Green = ok, orange = low, red = empty."""
    ROW = 30

    def __init__(self, parent):
        super().__init__(parent, bg=T.CARD, highlightthickness=0, height=self.ROW * len(T.BLOOD_TYPES))
        self.stock = {}
        self.bind("<Configure>", lambda e: self.redraw())

    def set(self, stock):
        self.stock = stock
        self.redraw()

    def redraw(self):
        self.delete("all")
        w = self.winfo_width()
        if w < 120:                      # not laid out yet; <Configure> will call us again
            return
        label_w, count_w = 46, 40
        x0, x1 = label_w, w - count_w - 6
        top = max(max(self.stock.values(), default=0), LOW_STOCK_LIMIT * 2)
        for i, bt in enumerate(T.BLOOD_TYPES):
            n = self.stock.get(bt, 0)
            y = i * self.ROW + self.ROW / 2
            self.create_text(0, y, text=bt, anchor="w", fill=T.TEXT, font=(T.FONT, 10, "bold"))
            self.create_rectangle(x0, y - 8, x1, y + 8, fill=T.BG, outline="")
            if n > 0:
                self.create_rectangle(x0, y - 8, x0 + (x1 - x0) * n / top, y + 8,
                                      fill=T.stock_color(n), outline="")
            self.create_text(w, y, text=str(n), anchor="e", fill=T.stock_color(n),
                             font=(T.FONT, 10, "bold"))


def _clear(frame):
    for child in frame.winfo_children():
        child.destroy()


# ------------------------------------------------------------------
# The page
# ------------------------------------------------------------------
class DashboardPage(tk.Frame):
    MAX_ALERTS = 5
    MAX_RECENT = 6

    def __init__(self, parent, app):
        super().__init__(parent, bg=T.BG)
        self.app = app

        # ---- top bar: updated time + refresh button
        top = tk.Frame(self, bg=T.BG)
        top.pack(fill="x", pady=(0, 10))
        self.updated = T.label(top, "", "small", bg=T.BG)
        self.updated.pack(side="left")
        T.button(top, "Refresh", self.refresh, kind="secondary").pack(side="right")

        # ---- row 1: four stat cards
        cards = tk.Frame(self, bg=T.BG)
        cards.pack(fill="x")
        self.c_donors = StatCard(cards, "Total Donors", T.BLUE)
        self.c_units = StatCard(cards, "Blood Units", T.TEAL)
        self.c_requests = StatCard(cards, "Requests", T.ORANGE)
        self.c_low = StatCard(cards, "Low Stock", T.PRIMARY)
        for col, c in enumerate((self.c_donors, self.c_units, self.c_requests, self.c_low)):
            cards.grid_columnconfigure(col, weight=1, uniform="stat")
            c.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 12, 0))

        # ---- row 2: stock overview (left) | alerts + recent activity (right)
        lower = tk.Frame(self, bg=T.BG)
        lower.pack(fill="both", expand=True, pady=(14, 0))
        lower.grid_columnconfigure(0, weight=3, uniform="low")
        lower.grid_columnconfigure(1, weight=2, uniform="low")
        lower.grid_rowconfigure(0, weight=1)

        stock_card, stock_body = make_panel(lower, "Blood Stock Overview")
        stock_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.bars = StockBars(stock_body)
        self.bars.pack(fill="x")
        legend = tk.Frame(stock_body, bg=T.CARD)
        legend.pack(anchor="w", pady=(8, 0))
        for color, text in ((T.SUCCESS, f"OK ({LOW_STOCK_LIMIT}+ units)"),
                            (T.WARNING, f"Low (under {LOW_STOCK_LIMIT})"), (T.DANGER, "Empty")):
            tk.Label(legend, text="\u25CF", bg=T.CARD, fg=color, font=T.F_SMALL).pack(side="left")
            T.label(legend, text + "   ", "small").pack(side="left")

        right = tk.Frame(lower, bg=T.BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(0, weight=1, uniform="r")
        right.grid_rowconfigure(1, weight=1, uniform="r")
        right.grid_columnconfigure(0, weight=1)

        alerts_card, self.alerts_body = make_panel(right, "Alerts")
        alerts_card.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        recent_card, self.recent_body = make_panel(right, "Recent Activity")
        recent_card.grid(row=1, column=0, sticky="nsew")

    # ---------------------------------------------------------------- data
    def refresh(self):
        """Called by main.py every time the page opens (and by the Refresh button)."""
        s = load_snapshot()

        self.c_donors.set(s["total_donors"], "registered donors")

        note = f"{s['expired_units']} expired" if s["expired_units"] else "all in date"
        self.c_units.set(s["available_units"], note, T.DANGER if s["expired_units"] else T.MUTED)

        if s["urgent_pending"]:
            self.c_requests.set(s["pending_requests"], f"{s['urgent_pending']} urgent pending", T.DANGER)
        else:
            self.c_requests.set(s["pending_requests"], f"pending of {s['total_requests']} total")

        low = s["low_stock_count"]
        self.c_low.set(low, "blood types need attention" if low else "stock is healthy",
                       T.DANGER if low else T.SUCCESS)

        self.bars.set(s["stock"])
        self._fill_alerts(s["alerts"])
        self._fill_recent(s["recent"])
        self.updated.config(text="Last updated " + datetime.now().strftime("%H:%M:%S"))

    # ---------------------------------------------------------------- lists
    def _fill_alerts(self, alerts):
        _clear(self.alerts_body)
        if not alerts:
            row = tk.Frame(self.alerts_body, bg=T.CARD)
            row.pack(fill="x", pady=4)
            tk.Label(row, text="\u25CF", bg=T.CARD, fg=T.SUCCESS, font=T.F_SMALL).pack(side="left")
            T.label(row, "  No alerts - everything looks good", "body").pack(side="left")
            return
        for level, text in alerts[:self.MAX_ALERTS]:
            color = T.DANGER if level == "danger" else T.WARNING
            row = tk.Frame(self.alerts_body, bg=T.CARD)
            row.pack(fill="x", pady=3)
            tk.Label(row, text="\u25CF", bg=T.CARD, fg=color, font=T.F_SMALL).pack(side="left", anchor="n", pady=2)
            tk.Label(row, text=text, bg=T.CARD, fg=T.TEXT, font=T.F_BODY, anchor="w",
                     justify="left", wraplength=300).pack(side="left", fill="x", expand=True, padx=(6, 0))
        extra = len(alerts) - self.MAX_ALERTS
        if extra > 0:
            T.label(self.alerts_body, f"+ {extra} more alert(s)", "small").pack(fill="x", pady=(4, 0))

    def _fill_recent(self, items):
        _clear(self.recent_body)
        if not items:
            T.label(self.recent_body, "No activity yet", "muted").pack(fill="x", pady=4)
            return
        kind_color = {"Request": T.ORANGE, "Unit": T.TEAL, "Donor": T.BLUE}
        for it in items[:self.MAX_RECENT]:
            row = tk.Frame(self.recent_body, bg=T.CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=it["kind"], bg=T.CARD, fg=kind_color.get(it["kind"], T.MUTED),
                     font=(T.FONT, 9, "bold"), width=7, anchor="w").pack(side="left")
            detail_color = T.STATUS_COLORS.get(it.get("status"), T.MUTED)
            tk.Label(row, text=it["detail"], bg=T.CARD, fg=detail_color, font=T.F_SMALL,
                     anchor="e").pack(side="right")
            tk.Label(row, text=it["text"], bg=T.CARD, fg=T.TEXT, font=T.F_BODY,
                     anchor="w").pack(side="left", fill="x", expand=True)


# ------------------------------------------------------------------
# Run this file alone to test the page without main.py:  python dashboard_page.py
# ------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).resolve().parent.parent
    for sub in ("database", "gui"):
        sys.path.insert(0, str(root_dir / sub))

    root = tk.Tk()
    root.title("Dashboard")
    root.geometry("1000x650")
    root.configure(bg=T.BG)
    T.setup_styles(root)
    page = DashboardPage(root, root)
    page.pack(fill="both", expand=True, padx=24, pady=24)
    page.refresh()
    root.mainloop()
