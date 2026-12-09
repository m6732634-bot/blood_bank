"""
Blood Requests page - same look and structure as donors_page.py / stock_page.py.

Plugs into main.py:  "Requests": ("request_gui", "RequestFrame")

Screens (tabs):
    Create Request | View Requests | Search Request | Update Status | Urgent Requests

Backend (request_db.py):
    add_request(hospital, blood_type, units, urgent)  -> {"success", "message", "request_id"}
    get_all_requests()                                -> list[dict] (id, hospital, blood_type, units, status, urgent)
    update_request_status(request_id, new_status)     -> {"success", "message", "request_id", "new_status"}

If request_db.py is not found, a temporary in-memory demo backend is used so the page still runs.
"""
import tkinter as tk
from tkinter import ttk

import theme as T

BLOOD_TYPES = T.BLOOD_TYPES
STATUSES = ["Pending", "Approved", "Completed", "Rejected", "Cancelled"]
OPEN_STATUSES = ("Pending", "Approved")      # requests that still need blood

# ------------------------------------------------------------------
# Backend (real if request_db.py exists, otherwise a small demo one)
# ------------------------------------------------------------------
try:
    from request_db import add_request, get_all_requests, update_request_status
    BACKEND = True
except ImportError:
    BACKEND = False
    _FAKE = [
        {"id": 1, "hospital": "Cairo University Hospital", "blood_type": "O-", "units": 3, "status": "Pending", "urgent": 1},
        {"id": 2, "hospital": "Ain Shams Hospital", "blood_type": "A+", "units": 2, "status": "Approved", "urgent": 0},
        {"id": 3, "hospital": "Dar Al Fouad", "blood_type": "B+", "units": 1, "status": "Completed", "urgent": 0},
    ]

    def add_request(hospital, blood_type, units, urgent):
        new_id = max([r["id"] for r in _FAKE], default=0) + 1
        _FAKE.append({"id": new_id, "hospital": hospital.strip(), "blood_type": blood_type,
                      "units": units, "status": "Pending", "urgent": int(urgent)})
        return {"success": True, "message": "Request added successfully.", "request_id": new_id}

    def get_all_requests():
        return [dict(r) for r in _FAKE]

    def update_request_status(request_id, new_status):
        for r in _FAKE:
            if r["id"] == request_id:
                r["status"] = new_status
                return {"success": True, "message": "Request status updated successfully.",
                        "request_id": request_id, "new_status": new_status}
        return {"success": False, "message": "Request not found."}


# ------------------------------------------------------------------
# Logic helpers (no GUI)
# ------------------------------------------------------------------
def validate(hospital, blood_type, units):
    """-> ((hospital, blood_type, units), '') or (None, 'error message')."""
    hospital, units = hospital.strip(), units.strip()
    if not hospital:
        return None, "Hospital name is required"
    if blood_type not in BLOOD_TYPES:
        return None, "Please choose a blood type"
    if not units.isdigit() or int(units) <= 0:
        return None, "Units must be a positive whole number"
    return (hospital, blood_type, int(units)), ""


def filter_requests(rows, query="", blood_type="All", status="All"):
    """Keep rows whose hospital / id contains `query` and match the blood type and status."""
    q = query.strip().lower()
    out = []
    for r in rows:
        if blood_type != "All" and r.get("blood_type") != blood_type:
            continue
        if status != "All" and r.get("status") != status:
            continue
        if q and q not in str(r.get("hospital", "")).lower() and q != str(r.get("id")):
            continue
        out.append(r)
    return out


def _load_all():
    """-> (rows, error_text). Never raises."""
    try:
        return [dict(r) for r in (get_all_requests() or [])], ""
    except Exception as e:                       # noqa: BLE001
        return [], str(e)


# ------------------------------------------------------------------
# Small GUI helpers (same as the other pages)
# ------------------------------------------------------------------
def make_button(parent, text, command, primary=True):
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0, cursor="hand2",
                     font=(T.FONT, 10, "bold"), padx=18, pady=8,
                     bg=T.PRIMARY if primary else "#EEF2F6",
                     fg="white" if primary else T.TEXT,
                     activebackground=T.PRIMARY_DARK if primary else "#DDE4EA",
                     activeforeground="white" if primary else T.TEXT)


def make_entry(parent, var, width=32):
    return tk.Entry(parent, textvariable=var, width=width, font=T.F_BODY, relief="flat", bg="#F4F7F9",
                    highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY)


def show(label, text, ok=True):
    label.config(text=text, fg=T.GREEN if ok else T.PRIMARY)


def heading(parent, title, subtitle=""):
    tk.Label(parent, text=title, bg=T.CARD, fg=T.TEXT, font=T.F_H2, anchor="w").pack(fill="x", padx=24, pady=(20, 2))
    if subtitle:
        tk.Label(parent, text=subtitle, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").pack(fill="x", padx=24)


class RequestTable(tk.Frame):
    """Table of requests. selected() returns the full row dict of the highlighted row."""
    COLS = (("id", "ID", 60), ("hospital", "Hospital", 260), ("blood_type", "Blood", 80),
            ("units", "Units", 80), ("status", "Status", 120), ("urgent", "Urgent", 80))

    def __init__(self, parent, height=12):
        super().__init__(parent, bg=T.CARD)
        self._rows = {}
        self.tree = ttk.Treeview(self, columns=[c[0] for c in self.COLS], show="headings",
                                 height=height, selectmode="browse")
        for key, title, width in self.COLS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w")
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.tree.tag_configure("urgent", background="#FDF3F4")
        for status, color in T.STATUS_COLORS.items():
            self.tree.tag_configure(status, foreground=color)

    def load(self, rows):
        self.tree.delete(*self.tree.get_children())
        self._rows = {}
        for r in rows:
            iid = str(r.get("id"))
            self._rows[iid] = r
            vals = [r.get("id"), r.get("hospital"), r.get("blood_type"), r.get("units"),
                    r.get("status"), "Yes" if r.get("urgent") else "No"]
            tags = [r.get("status") or ""]
            if r.get("urgent"):
                tags.append("urgent")
            self.tree.insert("", "end", iid=iid, values=vals, tags=tags)

    def selected(self):
        sel = self.tree.selection()
        return self._rows.get(sel[0]) if sel else None


# ------------------------------------------------------------------
# The five screens (tabs)
# ------------------------------------------------------------------
class CreateTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        heading(self, "Create Blood Request", "A hospital asks the blood bank for blood units.")

        self.hospital = tk.StringVar()
        self.blood = tk.StringVar(value=BLOOD_TYPES[0])
        self.units = tk.StringVar(value="1")
        self.urgent = tk.IntVar(value=0)

        form = tk.Frame(self, bg=T.CARD)
        form.pack(anchor="w", padx=24, pady=8)
        self._label(form, 0, "Hospital")
        make_entry(form, self.hospital).grid(row=1, column=0, sticky="w", ipady=4)
        self._label(form, 2, "Blood type")
        ttk.Combobox(form, textvariable=self.blood, values=BLOOD_TYPES,
                     state="readonly", width=10).grid(row=3, column=0, sticky="w", ipady=2)
        self._label(form, 4, "Units")
        ttk.Spinbox(form, from_=1, to=100, textvariable=self.units, width=8).grid(
            row=5, column=0, sticky="w", ipady=3)
        tk.Checkbutton(form, text="Urgent request", variable=self.urgent, bg=T.CARD, fg=T.TEXT,
                       activebackground=T.CARD, selectcolor=T.CARD, font=T.F_BODY,
                       cursor="hand2").grid(row=6, column=0, sticky="w", pady=(14, 0))

        row = tk.Frame(self, bg=T.CARD)
        row.pack(anchor="w", padx=24, pady=(8, 0))
        make_button(row, "Add Request", self.submit).pack(side="left")
        make_button(row, "Clear", self.clear, primary=False).pack(side="left", padx=8)
        self.status = tk.Label(self, text="", bg=T.CARD, font=T.F_BODY, anchor="w")
        self.status.pack(fill="x", padx=24, pady=12)

    @staticmethod
    def _label(form, row, text):
        tk.Label(form, text=text, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").grid(
            row=row, column=0, sticky="w", pady=(10, 2))

    def clear(self):
        self.hospital.set("")
        self.blood.set(BLOOD_TYPES[0])
        self.units.set("1")
        self.urgent.set(0)

    def submit(self):
        cleaned, err = validate(self.hospital.get(), self.blood.get(), self.units.get())
        if err:
            show(self.status, err, ok=False)
            return
        hospital, blood, units = cleaned
        res = add_request(hospital, blood, units, bool(self.urgent.get()))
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
        heading(self, "View Requests", "All blood requests. Urgent requests have a pink background.")
        top = tk.Frame(self, bg=T.CARD)
        top.pack(fill="x", padx=24, pady=(8, 8))
        self.count = tk.Label(top, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY)
        self.count.pack(side="left")
        make_button(top, "Refresh", page.refresh_data, primary=False).pack(side="right")
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def reload(self, rows):
        self.table.load(rows)
        self.count.config(text=f"{len(rows)} request(s)")


class SearchTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.rows = []
        heading(self, "Search Request", "Search by hospital name or request ID, and filter by blood type and status.")
        bar = tk.Frame(self, bg=T.CARD)
        bar.pack(fill="x", padx=24, pady=(10, 8))
        self.query = tk.StringVar()
        entry = make_entry(bar, self.query, width=30)
        entry.pack(side="left", ipady=4)
        entry.bind("<Return>", lambda e: self.search())
        self.blood = tk.StringVar(value="All")
        ttk.Combobox(bar, textvariable=self.blood, values=["All"] + BLOOD_TYPES,
                     state="readonly", width=7).pack(side="left", padx=8)
        self.status = tk.StringVar(value="All")
        ttk.Combobox(bar, textvariable=self.status, values=["All"] + STATUSES,
                     state="readonly", width=11).pack(side="left")
        make_button(bar, "Search", self.search).pack(side="left", padx=8)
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


class UpdateStatusTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        self.current = None
        heading(self, "Update Request Status", "Select a request from the table, choose the new status, then update.")
        body = tk.Frame(self, bg=T.CARD)
        body.pack(fill="both", expand=True, padx=24, pady=(8, 16))
        self.table = RequestTable(body, height=10)
        self.table.pack(side="left", fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", lambda e: self.on_select())

        side = tk.Frame(body, bg=T.CARD)
        side.pack(side="left", fill="y", padx=(20, 0))
        self.info = tk.Label(side, text="No request selected", bg=T.CARD, fg=T.TEXT, font=T.F_BODY,
                             anchor="w", justify="left", wraplength=240)
        self.info.pack(fill="x")
        tk.Label(side, text="New status", bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").pack(
            fill="x", pady=(14, 2))
        self.new_status = tk.StringVar(value=STATUSES[1])
        ttk.Combobox(side, textvariable=self.new_status, values=STATUSES,
                     state="readonly", width=14).pack(anchor="w", ipady=2)
        make_button(side, "Update Status", self.update).pack(anchor="w", pady=(14, 0))
        self.status = tk.Label(side, text="", bg=T.CARD, font=T.F_BODY, anchor="w",
                               wraplength=240, justify="left")
        self.status.pack(fill="x", pady=10)

    def on_select(self):
        self.current = self.table.selected()
        if self.current:
            r = self.current
            self.info.config(text=f"#{r['id']}  {r['hospital']}\n{r['units']} x {r['blood_type']}   "
                                  f"(now: {r['status']})")
            self.status.config(text="")

    def update(self):
        if not self.current:
            show(self.status, "Select a request first", ok=False)
            return
        res = update_request_status(int(self.current["id"]), self.new_status.get())
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Status updated" if ok else "Failed"), ok)
        if ok:
            self.page.refresh_data()

    def reload(self, rows):
        self.table.load(rows)
        self.current = None
        self.info.config(text="No request selected")


class UrgentTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        heading(self, "Urgent Requests", "Urgent requests that are still Pending or Approved.")
        top = tk.Frame(self, bg=T.CARD)
        top.pack(fill="x", padx=24, pady=(8, 8))
        self.count = tk.Label(top, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY)
        self.count.pack(side="left")
        make_button(top, "Refresh", page.refresh_data, primary=False).pack(side="right")
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def reload(self, rows):
        urgent = [r for r in rows if r.get("urgent") and r.get("status") in OPEN_STATUSES]
        self.table.load(urgent)
        self.count.config(text=f"{len(urgent)} open urgent request(s)")


# ------------------------------------------------------------------
# The page main.py loads
# ------------------------------------------------------------------
class RequestFrame(tk.Frame):
    def __init__(self, parent, app=None):
        super().__init__(parent, bg=T.BG)
        self.app = app
        self._style()
        self.banner = tk.Label(self, text="", bg=T.BG, fg=T.PRIMARY, font=T.F_SMALL, anchor="w")
        self.banner.pack(fill="x")
        card = tk.Frame(self, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.nb = ttk.Notebook(card, style="Request.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabs = []
        for title, cls in (("Create Request", CreateTab), ("View Requests", ViewTab),
                           ("Search Request", SearchTab), ("Update Status", UpdateStatusTab),
                           ("Urgent Requests", UrgentTab)):
            tab = cls(self.nb, self)
            self.nb.add(tab, text=f"  {title}  ")
            self.tabs.append(tab)

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Request.TNotebook", background=T.CARD, borderwidth=0)
        s.configure("Request.TNotebook.Tab", padding=(14, 8), font=T.F_BODY,
                    background="#F4F7F9", foreground=T.MUTED, borderwidth=0)
        s.map("Request.TNotebook.Tab", background=[("selected", T.PRIMARY_LIGHT)],
              foreground=[("selected", T.PRIMARY)])
        s.configure("Treeview", rowheight=28, font=T.F_BODY, background=T.CARD,
                    fieldbackground=T.CARD, foreground=T.TEXT, bordercolor=T.BORDER)
        s.configure("Treeview.Heading", font=(T.FONT, 10, "bold"), background="#F4F7F9",
                    foreground=T.TEXT, relief="flat")
        s.map("Treeview", background=[("selected", T.PRIMARY_LIGHT)],
              foreground=[("selected", T.PRIMARY)])

    def refresh_data(self):
        """Reload requests from the backend and give them to every tab."""
        rows, err = _load_all()
        if err:
            self.banner.config(text=f"Could not load requests: {err}")
        elif not BACKEND:
            self.banner.config(text="Demo mode: request_db.py not found, data is temporary.")
        else:
            self.banner.config(text="")
        for tab in self.tabs:
            tab.reload(rows)

    def refresh(self):                      # called by main.py every time the page opens
        self.refresh_data()


RequestsPage = RequestFrame                 # alias, in case main.py uses this name


# ------------------------------------------------------------------
# Run this file alone to test the page without main.py:  python request_gui.py
# ------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Blood Requests")
    root.geometry("1000x650")
    root.configure(bg=T.BG)
    page = RequestFrame(root, root)
    page.pack(fill="both", expand=True, padx=24, pady=24)
    page.refresh()
    root.mainloop()
