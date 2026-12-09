"""Requests page.

Plugs into main.py:  "Requests": ("request_gui", "RequestFrame")

    RequestFrame(parent, app)   -> a tk.Frame
    page.refresh()              -> re-reads the database (main.py calls it every time the page opens)

Backend (request_db.py) - the only functions that exist:
    add_request(hospital, blood_type, units, urgent)  -> {"success", "message", "request_id"}
    get_all_requests()                                -> list[dict] (id, hospital, blood_type, units, status, urgent)
    update_request_status(request_id, new_status)     -> {"success", "message", ...}

Tabs: Create | View | Search | Update Status | Urgent
All colors / fonts come from theme.py.
"""
import tkinter as tk
from tkinter import ttk, messagebox as mb

import theme as T
from request_db import add_request, get_all_requests, update_request_status

STATUSES = ["Pending", "Approved", "Completed", "Rejected", "Cancelled"]
OPEN_STATUSES = ("Pending", "Approved")
COLS = ("ID", "Hospital", "Blood", "Units", "Status", "Urgent")
WIDTHS = (60, 260, 80, 80, 120, 80)


# ------------------------------------------------------------------
# ttk styles (own style names, so other pages are not affected)
# ------------------------------------------------------------------
def _setup_styles(widget):
    s = ttk.Style(widget)
    s.configure("Req.Treeview", background=T.CARD, fieldbackground=T.CARD,
                foreground=T.TEXT, rowheight=28, font=T.F_BODY, borderwidth=0)
    s.configure("Req.Treeview.Heading", background=T.BG, foreground=T.TEXT,
                font=(T.FONT, 10, "bold"), relief="flat")
    s.map("Req.Treeview", background=[("selected", T.PRIMARY_LIGHT)],
          foreground=[("selected", T.TEXT)])
    s.configure("Req.TNotebook", background=T.BG, borderwidth=0)
    s.configure("Req.TNotebook.Tab", padding=(14, 8), font=T.F_BODY)
    s.map("Req.TNotebook.Tab",
          background=[("selected", T.PRIMARY_LIGHT)],
          foreground=[("selected", T.PRIMARY)])


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
class RequestTable(tk.Frame):
    """Treeview + scrollbar. Urgent rows have a soft red background."""

    def __init__(self, parent, height=12):
        super().__init__(parent, bg=T.CARD)
        self.tree = ttk.Treeview(self, columns=COLS, show="headings", height=height,
                                 style="Req.Treeview", selectmode="browse")
        for col, width in zip(COLS, WIDTHS):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="w" if col == "Hospital" else "center")
        bar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")

        self.tree.tag_configure("urgent", background=T.PRIMARY_LIGHT)
        for status, color in T.STATUS_COLORS.items():
            self.tree.tag_configure(status, foreground=color)

    def fill(self, rows):
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            tags = [r.get("status", "")]
            if r.get("urgent"):
                tags.append("urgent")
            self.tree.insert("", "end", tags=tags, values=(
                r["id"], r["hospital"], r["blood_type"], r["units"],
                r["status"], "Yes" if r.get("urgent") else "No"))

    def selected_id(self):
        sel = self.tree.selection()
        return int(self.tree.item(sel[0])["values"][0]) if sel else None


def _field(parent, row, text):
    T.label(parent, text, "body").grid(row=row, column=0, sticky="w", pady=6, padx=(0, 16))


def _panel(parent):
    return tk.Frame(parent, bg=T.CARD)


# ------------------------------------------------------------------
# Tabs
# ------------------------------------------------------------------
class CreateTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        form = _panel(self)
        form.pack(anchor="nw", padx=20, pady=20)

        self.hospital = tk.StringVar()
        self.blood = tk.StringVar(value=T.BLOOD_TYPES[0])
        self.units = tk.StringVar(value="1")
        self.urgent = tk.IntVar(value=0)

        _field(form, 0, "Hospital")
        ttk.Entry(form, textvariable=self.hospital, width=32).grid(row=0, column=1, sticky="w")
        _field(form, 1, "Blood Type")
        ttk.Combobox(form, textvariable=self.blood, values=T.BLOOD_TYPES,
                     state="readonly", width=10).grid(row=1, column=1, sticky="w")
        _field(form, 2, "Units")
        ttk.Spinbox(form, from_=1, to=100, textvariable=self.units, width=8).grid(row=2, column=1, sticky="w")
        tk.Checkbutton(form, text="Urgent request", variable=self.urgent, bg=T.CARD, fg=T.TEXT,
                       activebackground=T.CARD, selectcolor=T.CARD, font=T.F_BODY
                       ).grid(row=3, column=1, sticky="w", pady=6)

        T.button(form, "Add Request", self.add).grid(row=4, column=1, sticky="w", pady=(10, 0))
        self.msg = T.label(form, "", "small")
        self.msg.grid(row=5, column=1, sticky="w", pady=(8, 0))

    def add(self):
        units_text = self.units.get().strip()
        if not units_text.isdigit() or int(units_text) <= 0:
            self.msg.config(text="Units must be a positive number.", fg=T.DANGER)
            return
        result = add_request(self.hospital.get(), self.blood.get(),
                             int(units_text), bool(self.urgent.get()))
        if result["success"]:
            self.msg.config(text=f"{result['message']} (#{result['request_id']})", fg=T.SUCCESS)
            self.hospital.set("")
            self.units.set("1")
            self.urgent.set(0)
            self.page.refresh()
        else:
            self.msg.config(text=result["message"], fg=T.DANGER)


class ViewTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        top = _panel(self)
        top.pack(fill="x", padx=16, pady=(14, 8))
        self.count = T.label(top, "", "small")
        self.count.pack(side="left")
        T.button(top, "Refresh", page.refresh, kind="secondary").pack(side="right")
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    def show(self, rows):
        self.table.fill(rows)
        self.count.config(text=f"{len(rows)} request(s)")


class SearchTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        bar = _panel(self)
        bar.pack(fill="x", padx=16, pady=(14, 8))

        self.q = tk.StringVar()
        self.blood = tk.StringVar(value="All")
        self.status = tk.StringVar(value="All")

        T.label(bar, "Hospital / ID", "small").pack(side="left")
        entry = ttk.Entry(bar, textvariable=self.q, width=24)
        entry.pack(side="left", padx=(6, 14))
        T.label(bar, "Blood", "small").pack(side="left")
        ttk.Combobox(bar, textvariable=self.blood, values=["All"] + T.BLOOD_TYPES,
                     state="readonly", width=6).pack(side="left", padx=(6, 14))
        T.label(bar, "Status", "small").pack(side="left")
        ttk.Combobox(bar, textvariable=self.status, values=["All"] + STATUSES,
                     state="readonly", width=11).pack(side="left", padx=(6, 14))
        T.button(bar, "Clear", self.clear, kind="secondary").pack(side="left")

        self.count = T.label(self, "", "small")
        self.count.pack(fill="x", padx=16)
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        for var in (self.q, self.blood, self.status):
            var.trace_add("write", lambda *_: self.apply())

    def clear(self):
        self.q.set("")
        self.blood.set("All")
        self.status.set("All")

    def apply(self):
        text = self.q.get().strip().lower()
        rows = []
        for r in self.page.rows:
            if self.blood.get() != "All" and r["blood_type"] != self.blood.get():
                continue
            if self.status.get() != "All" and r["status"] != self.status.get():
                continue
            if text and text not in str(r["hospital"]).lower() and text != str(r["id"]):
                continue
            rows.append(r)
        self.table.fill(rows)
        self.count.config(text=f"{len(rows)} result(s)")


class UpdateTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        self.table = RequestTable(self, height=10)
        self.table.pack(fill="both", expand=True, padx=16, pady=(14, 8))

        bar = _panel(self)
        bar.pack(fill="x", padx=16, pady=(0, 16))
        self.status = tk.StringVar(value="Approved")
        T.label(bar, "New status", "body").pack(side="left")
        ttk.Combobox(bar, textvariable=self.status, values=STATUSES,
                     state="readonly", width=12).pack(side="left", padx=10)
        T.button(bar, "Update Status", self.update).pack(side="left")
        self.msg = T.label(bar, "", "small")
        self.msg.pack(side="left", padx=14)

    def update(self):
        request_id = self.table.selected_id()
        if request_id is None:
            self.msg.config(text="Select a request first.", fg=T.DANGER)
            return
        result = update_request_status(request_id, self.status.get())
        if result["success"]:
            self.msg.config(text=f"#{request_id} is now {result['new_status']}.", fg=T.SUCCESS)
            self.page.refresh()
        else:
            self.msg.config(text=result["message"], fg=T.DANGER)


class UrgentTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        top = _panel(self)
        top.pack(fill="x", padx=16, pady=(14, 8))
        self.count = T.label(top, "", "small")
        self.count.pack(side="left")
        self.table = RequestTable(self)
        self.table.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    def show(self, rows):
        urgent = [r for r in rows if r.get("urgent") and r.get("status") in OPEN_STATUSES]
        self.table.fill(urgent)
        self.count.config(text=f"{len(urgent)} open urgent request(s)")


# ------------------------------------------------------------------
# The page
# ------------------------------------------------------------------
class RequestFrame(tk.Frame):
    def __init__(self, parent, app=None):
        super().__init__(parent, bg=T.BG)
        self.app = app
        self.rows = []
        _setup_styles(self)

        self.nb = ttk.Notebook(self, style="Req.TNotebook")
        self.nb.pack(fill="both", expand=True)

        self.create_tab = CreateTab(self.nb, self)
        self.view_tab = ViewTab(self.nb, self)
        self.search_tab = SearchTab(self.nb, self)
        self.update_tab = UpdateTab(self.nb, self)
        self.urgent_tab = UrgentTab(self.nb, self)
        for tab, name in ((self.create_tab, "Create Request"), (self.view_tab, "View Requests"),
                          (self.search_tab, "Search"), (self.update_tab, "Update Status"),
                          (self.urgent_tab, "Urgent")):
            self.nb.add(tab, text=name)

        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.refresh())
        self.refresh()

    def refresh(self):
        """Called by main.py every time the page opens (and after every change)."""
        self.rows = get_all_requests()
        self.view_tab.show(self.rows)
        self.search_tab.apply()
        self.update_tab.table.fill(self.rows)
        self.urgent_tab.show(self.rows)
