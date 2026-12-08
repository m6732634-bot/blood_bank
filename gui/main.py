"""Blood Bank Manager - main window.

This file connects every screen into ONE window:

    +-----------+--------------------------------------------+
    |  Sidebar  |  Page title                                |
    |  (navy)   |  ----------------------------------------  |
    |           |  The page you clicked in the sidebar       |
    +-----------+--------------------------------------------+

Run:   python main.py

Project layout it expects (main.py can sit in the project root or next to the pages):

    project/
        main.py                 <- this file
        gui/      theme.py  theme_extras.py  sidebar.py  dashboard_page.py  dashboard_data.py
                  donors_page.py  stock_page.py  requests_page.py
        database/ connection.py  schema.py  donor_db.py  blood_unit_db.py  request_db.py  blood_bank.db

To add a new page later: write a class  MyPage(parent, app)  with a  refresh()  method,
then add ONE line to PAGES below.
"""
import importlib
import sys
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import messagebox

# ------------------------------------------------------------------
# 1) Make every folder importable (pages use flat imports: `import theme`, `import donor_db` ...)
# ------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
_paths = []
for base in (HERE, HERE.parent):
    for p in (base, base / "database", base / "gui"):
        if p.is_dir() and str(p) not in _paths:
            _paths.append(str(p))
sys.path[:0] = [p for p in _paths if p not in sys.path]

import theme as T                      # noqa: E402  (must come after the sys.path setup)
import theme_extras                    # noqa: E402,F401  (adds the extra helpers to T; theme.py stays untouched)
from sidebar import Sidebar            # noqa: E402


# ------------------------------------------------------------------
# 2) The page list. Order = order in the sidebar.
#    value = ("module_name", "ClassName")  or  a class / function(parent, app)
#    Pages are created the first time they are opened, so a broken page can't stop the app.
# ------------------------------------------------------------------
PAGES = {
    "Dashboard": ("dashboard_page", "DashboardPage"),
    "Donors": ("donors_page", "DonorsPage"),
    "Stock": ("stock_page", "StockPage"),
    "Requests": ("requests_page", "RequestsPage"),
}
START_PAGE = "Dashboard"


class ErrorPage(tk.Frame):
    """Shown instead of a page that failed to load, so the rest of the app keeps working."""

    def __init__(self, parent, app, name, error):
        super().__init__(parent, bg=T.BG)
        box = T.card(self)
        box.pack(fill="x", pady=10)
        T.label(box, f"Could not open '{name}'", "h2").pack(fill="x", padx=20, pady=(18, 4))
        T.label(box, str(error), "body", wraplength=700, justify="left").pack(fill="x", padx=20)
        T.label(box, "Details are printed in the terminal.", "small").pack(fill="x", padx=20, pady=(6, 10))
        T.button(box, "Try again", lambda: app.reload_page(name)).pack(anchor="w", padx=20, pady=(0, 18))

    def refresh(self):
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Blood Bank Manager")
        self.geometry("1280x760")
        self.minsize(1050, 650)
        self.configure(bg=T.BG)
        T.setup_styles(self)

        self.pages = {}                 # name -> page (created on first visit)
        self.current_name = None

        self.sidebar = Sidebar(self, list(PAGES), on_select=self.show_page)
        self.sidebar.pack(side="left", fill="y")

        content = tk.Frame(self, bg=T.BG)
        content.pack(side="left", fill="both", expand=True, padx=24, pady=(20, 24))
        self.title_label = tk.Label(content, text="", bg=T.BG, fg=T.TEXT, font=T.F_TITLE, anchor="w")
        self.title_label.pack(fill="x", pady=(0, 12))
        self.body = tk.Frame(content, bg=T.BG)
        self.body.pack(fill="both", expand=True)

        self.show_page(START_PAGE)

    # ---------------------------------------------------------------- navigation
    def show_page(self, name):
        """Open a page by its sidebar name. Other pages can call it too: self.app.show_page('Stock')."""
        if name not in PAGES:
            return
        if self.current_name in self.pages:
            self.pages[self.current_name].pack_forget()

        page = self.pages.get(name) or self._build(name)
        self.pages[name] = page
        self.current_name = name

        page.pack(fill="both", expand=True)
        self.title_label.config(text=name)
        self.sidebar.set_active(name)
        self._refresh(name, page)

    def reload_page(self, name):
        """Throw the page away and build it again (used by the 'Try again' button)."""
        old = self.pages.pop(name, None)
        if old is not None:
            old.destroy()
        self.current_name = None
        self.show_page(name)

    def refresh_all(self):
        """Re-read the database for every page that is already created."""
        for name, page in self.pages.items():
            self._refresh(name, page)

    # ---------------------------------------------------------------- internals
    def _build(self, name):
        spec = PAGES[name]
        try:
            if callable(spec):
                return spec(self.body, self)
            module, cls = spec
            return getattr(importlib.import_module(module), cls)(self.body, self)
        except Exception as e:                                   # noqa: BLE001
            traceback.print_exc()
            return ErrorPage(self.body, self, name, f"{type(e).__name__}: {e}")

    def _refresh(self, name, page):
        try:
            page.refresh()
        except Exception as e:                                   # noqa: BLE001
            traceback.print_exc()
            messagebox.showerror("Error", f"Could not load data for '{name}':\n{e}")


if __name__ == "__main__":
    App().mainloop()
