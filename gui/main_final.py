"""main.py - الملف اللي بيربط كل نوافذ الـ GUI ببعض.

التشغيل:  python main.py

- Sidebar على الشمال، والصفحات على اليمين.
- كل ضغطة على الـ Sidebar بتفتح الصفحة المطلوبة وتنادي page.refresh().
- لو صفحة فيها error في الـ import أو الـ constructor، بتظهر رسالة بدل ما البرنامج يقع.
- مفيش أي تغيير في theme.py أو في أي صفحة.
"""
import importlib
import sys
import tkinter as tk
import traceback
from pathlib import Path

# ------------------------------------------------------------------
# Python path: بيدور على الملفات في فولدر main وفي database / gui / logic
# ------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
for folder in (ROOT, ROOT / "database", ROOT / "gui", ROOT / "logic"):
    if folder.is_dir() and str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import theme as T          # noqa: E402
from sidebar import Sidebar  # noqa: E402


# ------------------------------------------------------------------
# تسجيل الصفحات:  "اسم في الـ Sidebar": ("اسم الملف", "اسم الكلاس")
# الترتيب هنا هو نفس ترتيب الـ Sidebar
# ------------------------------------------------------------------
PAGES = {
    "Dashboard": ("dashboard_page", "DashboardPage"),
    "Donors":    ("donors_page",    "DonorsPage"),
    "Stock":     ("stock_page",     "StockPage"),
    "Requests":  ("request_gui_new", "RequestFrame"),
}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Blood Bank Manager")
        self.geometry("1200x720")
        self.minsize(1000, 620)
        self.configure(bg=T.BG)

        # ستايلات ttk من الـ theme (لو موجودة)
        if hasattr(T, "setup_styles"):
            T.setup_styles(self)

        self._pages = {}      # name -> page widget (بتتعمل أول مرة تتفتح بس)
        self.current = None

        # ---- Sidebar (يسار)
        self.sidebar = Sidebar(self, list(PAGES), on_select=self.show_page)
        self.sidebar.pack(side="left", fill="y")

        # ---- منطقة المحتوى (يمين): عنوان + الصفحة
        right = tk.Frame(self, bg=T.BG)
        right.pack(side="left", fill="both", expand=True)

        self.title_label = tk.Label(right, text="", bg=T.BG, fg=T.TEXT,
                                    font=T.F_TITLE, anchor="w")
        self.title_label.pack(fill="x", padx=24, pady=(20, 10))

        self.container = tk.Frame(right, bg=T.BG)
        self.container.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        self.show_page("Dashboard")

    # ---------------------------------------------------------------
    def _build_page(self, name):
        """يعمل الصفحة. لو فيها مشكلة يرجّع صفحة خطأ بدل ما يقع البرنامج."""
        module_name, class_name = PAGES[name]
        try:
            module = importlib.import_module(module_name)
            cls = getattr(module, class_name)
            try:
                return cls(self.container, self)      # الصفحات: (parent, app)
            except TypeError:
                return cls(self.container)            # request_gui: (parent) بس
        except Exception as error:                    # noqa: BLE001
            traceback.print_exc()
            return self._error_page(name, error)

    def _error_page(self, name, error):
        page = tk.Frame(self.container, bg=T.BG)
        box = tk.Frame(page, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
        box.pack(fill="x", pady=10)
        tk.Label(box, text=f"Could not open the {name} page", bg=T.CARD, fg=T.PRIMARY,
                 font=T.F_H2, anchor="w").pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(box, text=str(error), bg=T.CARD, fg=T.TEXT, font=T.F_BODY, anchor="w",
                 justify="left", wraplength=800).pack(fill="x", padx=16, pady=(0, 14))
        return page

    # ---------------------------------------------------------------
    def show_page(self, name):
        """بيتنادى من الـ Sidebar: يخفي الصفحة الحالية ويظهر المطلوبة."""
        if name not in PAGES:
            return

        if name not in self._pages:
            self._pages[name] = self._build_page(name)

        if self.current is not None:
            self.current.pack_forget()

        page = self._pages[name]
        page.pack(fill="both", expand=True)
        self.current = page

        self.sidebar.set_active(name)
        self.title_label.config(text=name)

        # كل مرة الصفحة تتفتح: حدّث الداتا من الـ database
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            try:
                refresh()
            except Exception:                          # noqa: BLE001
                traceback.print_exc()


if __name__ == "__main__":
    App().mainloop()
