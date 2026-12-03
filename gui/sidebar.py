"""Sidebar (Member 4).

A fixed navy column on the left with the logo and one item per page.
It only reports clicks: main.py decides which page to show.

    sidebar = Sidebar(parent, ["Dashboard", "Donors", ...], on_select=app.show_page)
    sidebar.set_active("Donors")
All colors come from theme.py (SIDEBAR_* constants).
"""
import tkinter as tk

import theme as T


class Sidebar(tk.Frame):
    WIDTH = 220

    def __init__(self, parent, items, on_select):
        super().__init__(parent, bg=T.SIDEBAR_BG, width=self.WIDTH)
        self.pack_propagate(False)                 # keep the fixed width
        self.on_select = on_select
        self.active = None
        self._rows = {}                            # name -> (row frame, accent bar, label)

        self._build_logo()
        tk.Frame(self, bg=T.SIDEBAR_HOVER, height=1).pack(fill="x", padx=20, pady=(0, 14))
        for name in items:
            self._add_item(name)
        self._build_footer()

    # ---------------------------------------------------------------- build
    def _build_logo(self):
        box = tk.Frame(self, bg=T.SIDEBAR_BG)
        box.pack(fill="x", padx=20, pady=(26, 18))
        line = tk.Frame(box, bg=T.SIDEBAR_BG)
        line.pack(anchor="w")
        tk.Label(line, text="BLOOD ", bg=T.SIDEBAR_BG, fg="white",
                 font=(T.FONT, 16, "bold")).pack(side="left")
        tk.Label(line, text="BANK", bg=T.SIDEBAR_BG, fg=T.LOGO_ACCENT,
                 font=(T.FONT, 16, "bold")).pack(side="left")
        tk.Label(box, text="Manager", bg=T.SIDEBAR_BG, fg=T.SIDEBAR_TEXT,
                 font=T.F_SMALL, anchor="w").pack(anchor="w")

    def _add_item(self, name):
        row = tk.Frame(self, bg=T.SIDEBAR_BG, cursor="hand2")
        row.pack(fill="x", pady=1)
        bar = tk.Frame(row, bg=T.SIDEBAR_BG, width=4)          # little accent strip on the left
        bar.pack(side="left", fill="y")
        lbl = tk.Label(row, text=name, bg=T.SIDEBAR_BG, fg=T.SIDEBAR_TEXT, font=(T.FONT, 11),
                       anchor="w", padx=20, pady=11, cursor="hand2")
        lbl.pack(side="left", fill="x", expand=True)
        self._rows[name] = (row, bar, lbl)

        for w in (row, bar, lbl):
            w.bind("<Button-1>", lambda e, n=name: self.on_select(n))
            w.bind("<Enter>", lambda e, n=name: self._hover(n, True))
            w.bind("<Leave>", lambda e, n=name: self._hover(n, False))

    def _build_footer(self):
        foot = tk.Frame(self, bg=T.SIDEBAR_BG)
        foot.pack(side="bottom", fill="x", padx=20, pady=18)
        tk.Label(foot, text="Blood Bank Manager", bg=T.SIDEBAR_BG, fg=T.SIDEBAR_TEXT,
                 font=T.F_SMALL, anchor="w").pack(anchor="w")
        tk.Label(foot, text="v1.0", bg=T.SIDEBAR_BG, fg=T.MUTED,
                 font=T.F_SMALL, anchor="w").pack(anchor="w")

    # ---------------------------------------------------------------- state
    def _paint(self, name, bg, fg, bar_color):
        row, bar, lbl = self._rows[name]
        row.config(bg=bg)
        bar.config(bg=bar_color)
        lbl.config(bg=bg, fg=fg)

    def _hover(self, name, inside):
        if name == self.active:
            return                                  # the open page keeps its active color
        if inside:
            self._paint(name, T.SIDEBAR_HOVER, "white", T.SIDEBAR_HOVER)
        else:
            self._paint(name, T.SIDEBAR_BG, T.SIDEBAR_TEXT, T.SIDEBAR_BG)

    def set_active(self, name):
        """Highlight the item of the page that is open now."""
        if self.active in self._rows:
            self._paint(self.active, T.SIDEBAR_BG, T.SIDEBAR_TEXT, T.SIDEBAR_BG)
        self.active = name
        if name in self._rows:
            self._paint(name, T.SIDEBAR_ACTIVE, T.SIDEBAR_ACTIVE_TEXT, T.LOGO_ACCENT)
