"""
Blood Requests page.

Plugs into main.py:  "Requests": ("requests_page", "RequestsPage")

Screens (tabs):
    Create Request | View Requests | Search Requests | Update Status | Urgent Requests

Backend (request_db.py):
    add_request(hospital, blood_type, units, urgent)  -> {"success", "message", "request_id"}
    get_all_requests()                                -> list[dict] (id, hospital, blood_type, units, status, urgent)
    update_request_status(request_id, new_status)     -> {"success", "message"}
Statuses allowed by the database: Pending, Approved, Completed, Rejected, Cancelled.
"""
import tkinter as tk
from tkinter import ttk

import theme as T
from request_db import add_request, get_all_requests, update_request_status

BLOOD_TYPES = T.BLOOD_TYPES
STATUSES = ["Pending", "Approved", "Completed", "Rejected", "Cancelled"]   # same list as the CHECK in schema.py


def _write(fn, *args):
    """Run add/update safely. Always returns {'success': bool, 'message': str}."""
    try:
        res = fn(*args)
    except Exception as e:                                   # noqa: BLE001
        return {"success": False, "message": str(e)}
    return res if isinstance(res, dict) else {"success": bool(res), "message": ""}


def show(label, text, ok=True):
    label.config(text=text, fg=T.GREEN if ok else T.PRIMARY)


def heading(parent, title, subtitle=""):
    tk.Label(parent, text=title, bg=T.CARD, fg=T.TEXT, font=T.F_H2, anchor="w").pack(fill="x", padx=24, pady=(20, 2))
    if subtitle:
        tk.Label(parent, text=subtitle, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").pack(fill="x", padx=24)


def entry(parent, var, width=32):
    return tk.Entry(parent, textvariable=var, width=width, font=T.F_BODY, relief="flat", bg="#F4F7F9",
                    highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY)


# ------------------------------------------------------------------
# Pure logic (no GUI)
# ------------------------------------------------------------------
def validate(hospital, blood_type, units):
    """-> ((hospital, blood_type, units), '') or (None, 'error message')."""
    hospital = hospital.strip()
    if not hospital:
        return None, "Hospital name is required"
    if blood_type not in BLOOD_TYPES:
        return None, "Please choose a blood type"
    units = units.strip()
    if not units.isdigit() or int(units) <= 0:
        return None, "Units must be a positive whole number"
    return (hospital, blood_type, int(units)), ""


def filter_requests(rows, query="", blood_type="All", status="All"):
    q = query.strip().lower()
    out = []
    for r in rows:
        if blood_type != "All" and r.get("blood_type") != blood_type:
            continue
        if status != "All" and r.get("status") != status:
            continue
        if q and q not in str(r.get("hospital", "")).lower():
            continue
        out.append(r)
    return out


# ------------------------------------------------------------------
# Table
# ------------------------------------------------------------------
class RequestTable(tk.Frame):
    """Table of requests. selected() returns the full row dict of the highlighted row."""
    COLS = (("id", "ID", 60), ("hospital", "Hospital", 240), ("blood_type", "Blood", 70),
            ("units", "Units", 70), ("status", "Status", 110), ("urgent", "Urgent", 80))

    def __init__(self, parent, height=12):
        super().__init__(parent, bg=T.CARD)
        self._rows = {}
        self.tree = ttk.Treeview(self, columns=[c[0] for c in self.COLS], show="headings",
                                 height=height, selectmode="browse")
        for key, title, width in self.COLS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w")
        for status, color in T.STATUS_COLORS.items():
            self.tree.tag_configure(status, foreground=color)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def load(self, rows):
        self.tree.delete(*self.tree.get_children())
        self._rows = {}
        for r in rows:
            iid = str(r.get("id"))
            self._rows[iid] = r
            vals = [("Yes" if r.get("urgent") else "No") if k == "urgent" else r.get(k, "") for k, _, _ in self.COLS]
            self.tree.insert("", "end", iid=iid, values=vals, tags=(r.get("status"),))

    def selected(self):
        sel = self.tree.selection()
        return self._rows.get(sel[0]) if sel else None


# ------------------------------------------------------------------
# The five screens. Each tab has reload(rows) called by the page.
# ------------------------------------------------------------------
class CreateTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        heading(self, "Create Blood Request", "A new request starts as Pending.")
        form = tk.Frame(self, bg=T.CARD)
        form.pack(anchor="w", padx=24, pady=8)
        self.hospital, self.blood = tk.StringVar(), tk.StringVar(value="A+")
        self.units, self.urgent = tk.StringVar(value="1"), tk.IntVar()
        fields = (("Hospital", entry(form, self.hospital)),
                  ("Blood type", ttk.Combobox(form, textvariable=self.blood, values=BLOOD_TYPES,
                                              state="readonly", width=10)),
                  ("Units", ttk.Spinbox(form, from_=1, to=50, textvariable=self.units, width=8)))
        for i, (text, widget) in enumerate(fields):
            tk.Label(form, text=text, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").grid(
                row=i * 2, column=0, sticky="w", pady=(10, 2))
            widget.grid(row=i * 2 + 1, column=0, sticky="w", ipady=3)
        tk.Checkbutton(form, text="Urgent", variable=self.urgent, bg=T.CARD, fg=T.TEXT, font=T.F_BODY,
                       activebackground=T.CARD, selectcolor=T.CARD).grid(row=6, column=0, sticky="w", pady=(12, 0))
        row = tk.Frame(self, bg=T.CARD)
        row.pack(anchor="w", padx=24, pady=(8, 0))
        T.button(row, "Add Request", self.submit).pack(side="left")
        T.button(row, "Clear", self.clear, kind="secondary").pack(side="left", padx=8)
        self.status = tk.Label(self, text="", bg=T.CARD, font=T.F_BODY, anchor="w")
        self.status.pack(fill="x", padx=24, pady=12)

    def clear(self):
        self.hospital.set("")
        self.blood.set("A+")
        self.units.set("1")
        self.urgent.set(0)

    def submit(self):
        cleaned, err = validate(self.hospital.get(), self.blood.get(), self.units.get())
        if err:
            show(self.status, err, ok=False)
            return
        res = _write(add_request, *cleaned, bool(self.urgent.get()))
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Request added" if ok else "Failed"), ok)
        if ok:
            self.clear()
            self.page.refresh_data()

    def reload(self, rows):
        pass


class ViewTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        heading(self, "View Requests", "All blood requests.")
        top = tk.Frame(self, bg=T.CARD)
        top.pack(fill="x", padx=24, pady=(8, 8))
        self.count = tk.Label(top, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY)
        self.count.pack(side="left")
        T.button(top, "Refresh", page.refresh_data, kind="secondary").pack(side="right")
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def reload(self, rows):
        self.table.load(rows)
        self.count.config(text=f"{len(rows)} request(s)")


class SearchTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.rows = []
        heading(self, "Search Requests", "Search by hospital name, and optionally filter by blood type and status.")
        bar = tk.Frame(self, bg=T.CARD)
        bar.pack(fill="x", padx=24, pady=(10, 8))
        self.query, self.blood, self.status = tk.StringVar(), tk.StringVar(value="All"), tk.StringVar(value="All")
        box = entry(bar, self.query, 28)
        box.pack(side="left", ipady=4)
        box.bind("<Return>", lambda e: self.search())
        ttk.Combobox(bar, textvariable=self.blood, values=["All"] + BLOOD_TYPES,
                     state="readonly", width=7).pack(side="left", padx=8)
        ttk.Combobox(bar, textvariable=self.status, values=["All"] + STATUSES,
                     state="readonly", width=11).pack(side="left")
        T.button(bar, "Search", self.search).pack(side="left", padx=8)
        self.count = tk.Label(self, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY, anchor="w")
        self.count.pack(fill="x", padx=24)
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(4, 20))

    def search(self):
        found = filter_requests(self.rows, self.query.get(), self.blood.get(), self.status.get())
        self.table.load(found)
        self.count.config(text=f"{len(found)} result(s)")

    def reload(self, rows):
        self.rows = rows
        self.search()


class UpdateTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        heading(self, "Update Request Status", "Select a request, choose the new status, then press Update.")
        self.table = RequestTable(self, height=10)
        self.table.pack(fill="both", expand=True, padx=24, pady=(8, 8))
        bar = tk.Frame(self, bg=T.CARD)
        bar.pack(anchor="w", padx=24, pady=(0, 6))
        self.new_status = tk.StringVar(value="Approved")
        ttk.Combobox(bar, textvariable=self.new_status, values=STATUSES, state="readonly",
                     width=14).pack(side="left", ipady=3)
        T.button(bar, "Update Status", self.update).pack(side="left", padx=8)
        self.status = tk.Label(self, text="", bg=T.CARD, font=T.F_BODY, anchor="w")
        self.status.pack(fill="x", padx=24, pady=(0, 14))

    def update(self):
        row = self.table.selected()
        if not row:
            show(self.status, "Select a request first", ok=False)
            return
        res = _write(update_request_status, int(row["id"]), self.new_status.get())
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Status updated" if ok else "Failed"), ok)
        if ok:
            self.page.refresh_data()

    def reload(self, rows):
        self.table.load(rows)


class UrgentTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        heading(self, "Urgent Requests", "Requests marked urgent. Open ones (Pending / Approved) come first.")
        self.count = tk.Label(self, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY, anchor="w")
        self.count.pack(fill="x", padx=24, pady=(10, 4))
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def reload(self, rows):
        urgent = [r for r in rows if r.get("urgent")]
        urgent.sort(key=lambda r: (r.get("status") not in ("Pending", "Approved"), -int(r.get("id") or 0)))
        self.table.load(urgent)
        self.count.config(text=f"{len(urgent)} urgent request(s)")


# ------------------------------------------------------------------
# The page main.py loads
# ------------------------------------------------------------------
class RequestsPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=T.BG)
        self.app = app
        card = T.card(self)
        card.pack(fill="both", expand=True)
        self.nb = ttk.Notebook(card)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabs = []
        for title, cls in (("Create Request", CreateTab), ("View Requests", ViewTab),
                           ("Search Requests", SearchTab), ("Update Status", UpdateTab),
                           ("Urgent Requests", UrgentTab)):
            tab = cls(self.nb, self)
            self.nb.add(tab, text=f"  {title}  ")
            self.tabs.append(tab)

    def refresh_data(self):
        """Reload requests from the database and give them to every tab."""
        rows = [dict(r) for r in get_all_requests()]
        for tab in self.tabs:
            tab.reload(rows)

    def refresh(self):                      # called by main.py every time the page opens
        self.refresh_data()


# ------------------------------------------------------------------
# Run this file alone to test the page:  python requests_page.py
# ------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Blood Requests")
    root.geometry("1000x650")
    root.configure(bg=T.BG)
    T.setup_styles(root)
    page = RequestsPage(root, root)
    page.pack(fill="both", expand=True, padx=24, pady=24)
    page.refresh()
    root.mainloop()
