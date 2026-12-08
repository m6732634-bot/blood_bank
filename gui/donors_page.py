"""
Donors Management page (Member 1).

Plugs into main.py automatically:  "Donors": ("donors_page", "DonorsPage")

Screens (tabs):
    Register Donor | View Donors | Search Donor | Eligibility Check | Update / Delete

Backend (donor_db.py):
    add_donor(name, blood_type, last_donation, phone)           -> {"success", "message", "donor_id"}
    get_donor(donor_id)                                         -> dict or None
    get_all_donors()                                            -> list[dict]
    update_donor(donor_id, name, blood_type, last_donation, phone) -> {"success", "message"}
    delete_donor(donor_id)                                      -> {"success", "message"}

If donor_db.py is not found, a temporary in-memory demo backend is used so the page still runs.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime, timedelta

import theme as T

ELIGIBILITY_DAYS = 90
          # minimum days between two whole-blood donations (change if your team uses another rule)
BLOOD_TYPES = T.BLOOD_TYPES
DATE_FMT = "%Y-%m-%d"

# ------------------------------------------------------------------
# Backend (real if donor_db.py exists, otherwise a small demo one)
# ------------------------------------------------------------------
try:
    from donor_db import add_donor, get_donor, get_all_donors, update_donor, delete_donor
    BACKEND = True
except ImportError:
    BACKEND = False
    _FAKE = [
        {"id": 1, "name": "Ahmed Ali", "blood_type": "O+", "last_donation": "2026-01-10", "phone": "01011111111"},
        {"id": 2, "name": "Sara Mohamed", "blood_type": "A-", "last_donation": None, "phone": "01022222222"},
        {"id": 3, "name": "Omar Hassan", "blood_type": "B+", "last_donation": "2026-11-01", "phone": "01033333333"},
    ]

    def add_donor(name, blood_type, last_donation, phone):
        if any(d["phone"] == phone for d in _FAKE):
            return {"success": False, "message": "Phone number already exists"}
        new_id = max([d["id"] for d in _FAKE], default=0) + 1
        _FAKE.append({"id": new_id, "name": name, "blood_type": blood_type,
                      "last_donation": last_donation, "phone": phone})
        return {"success": True, "message": "Donor added", "donor_id": new_id}

    def get_donor(donor_id):
        return next((dict(d) for d in _FAKE if d["id"] == donor_id), None)

    def get_all_donors():
        return [dict(d) for d in _FAKE]

    def update_donor(donor_id, name, blood_type, last_donation, phone):
        for d in _FAKE:
            if d["phone"] == phone and d["id"] != donor_id:
                return {"success": False, "message": "Phone number already exists"}
        for d in _FAKE:
            if d["id"] == donor_id:
                d.update(name=name, blood_type=blood_type, last_donation=last_donation, phone=phone)
                return {"success": True, "message": "Donor updated"}
        return {"success": False, "message": "Donor not found"}

    def delete_donor(donor_id):
        before = len(_FAKE)
        _FAKE[:] = [d for d in _FAKE if d["id"] != donor_id]
        if len(_FAKE) == before:
            return {"success": False, "message": "Donor not found"}
        return {"success": True, "message": "Donor deleted"}


def _write(fn, *args):
    """Run add/update/delete safely. Always returns {'success': bool, 'message': str}."""
    try:
        res = fn(*args)
    except Exception as e:
        return {"success": False, "message": str(e)}
    if isinstance(res, dict):
        return res
    return {"success": bool(res), "message": ""}


def _load_all():
    """-> (list of dict rows, error text). Never raises."""
    try:
        rows = []
        for r in get_all_donors() or []:
            d = dict(r)                       # works for dict and sqlite3.Row
            d.setdefault("id", d.get("donor_id"))
            rows.append(d)
        return rows, ""
    except Exception as e:
        return [], str(e)


# ------------------------------------------------------------------
# Pure logic (no GUI) - easy to test and to explain
# ------------------------------------------------------------------
def parse_date(text):
    """'YYYY-MM-DD' -> date. Empty -> None. Wrong format -> ValueError."""
    text = (text or "").strip()
    if not text:
        return None
    return datetime.strptime(text, DATE_FMT).date()


def validate(name, blood_type, last_donation, phone):
    """-> ((name, blood_type, last_donation_or_None, phone), '') or (None, 'error message')."""
    name, phone, last = name.strip(), phone.strip(), last_donation.strip()
    if not name:
        return None, "Name is required"
    if blood_type not in BLOOD_TYPES:
        return None, "Please choose a blood type"
    if not phone:
        return None, "Phone is required"
    if not phone.replace("+", "", 1).isdigit():
        return None, "Phone must contain digits only"
    if last:
        try:
            d = parse_date(last)
        except ValueError:
            return None, "Last donation must be YYYY-MM-DD (e.g. 2026-03-25)"
        if d > date.today():
            return None, "Last donation can't be in the future"
    return (name, blood_type, last or None, phone), ""


def eligibility(last_donation, today=None):
    """-> (eligible, days_since_last, next_eligible_date). No previous donation = eligible."""
    today = today or date.today()
    last = parse_date(last_donation)
    if last is None:
        return True, None, None
    days = (today - last).days
    return days >= ELIGIBILITY_DAYS, days, last + timedelta(days=ELIGIBILITY_DAYS)


def filter_donors(rows, query="", blood_type="All"):
    """Keep rows whose name/phone contains `query` and (optionally) match the blood type."""
    q = query.strip().lower()
    out = []
    for r in rows:
        if blood_type != "All" and r.get("blood_type") != blood_type:
            continue
        if q and q not in str(r.get("name", "")).lower() and q not in str(r.get("phone", "")):
            continue
        out.append(r)
    return out


# ------------------------------------------------------------------
# Small GUI helpers
# ------------------------------------------------------------------
def make_button(parent, text, command, primary=True):
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0, cursor="hand2",
                     font=(T.FONT, 10, "bold"), padx=18, pady=8,
                     bg=T.PRIMARY if primary else "#EEF2F6",
                     fg="white" if primary else T.TEXT,
                     activebackground="#C9231E" if primary else "#DDE4EA",
                     activeforeground="white" if primary else T.TEXT)


def show(label, text, ok=True):
    label.config(text=text, fg=T.GREEN if ok else T.PRIMARY)


def heading(parent, title, subtitle=""):
    tk.Label(parent, text=title, bg=T.CARD, fg=T.TEXT, font=T.F_H2, anchor="w").pack(fill="x", padx=24, pady=(20, 2))
    if subtitle:
        tk.Label(parent, text=subtitle, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").pack(fill="x", padx=24)


class DonorTable(tk.Frame):
    """Table of donors. selected() returns the full row dict of the highlighted row."""
    COLS = (("id", "ID", 60), ("name", "Name", 220), ("blood_type", "Blood", 70),
            ("last_donation", "Last Donation", 120), ("phone", "Phone", 140))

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

    def load(self, rows):
        self.tree.delete(*self.tree.get_children())
        self._rows = {}
        for r in rows:
            iid = str(r.get("id"))
            self._rows[iid] = r             # keep the real row (Treeview would turn '010...' into 10...)
            vals = ["" if r.get(k) is None else r.get(k) for k, _, _ in self.COLS]
            self.tree.insert("", "end", iid=iid, values=vals)

    def selected(self):
        sel = self.tree.selection()
        return self._rows.get(sel[0]) if sel else None


class DonorForm(tk.Frame):
    """The 4 input fields shared by Register and Update."""

    def __init__(self, parent):
        super().__init__(parent, bg=T.CARD)
        self.name, self.blood = tk.StringVar(), tk.StringVar()
        self.last, self.phone = tk.StringVar(), tk.StringVar()
        self._add(0, "Full name", self._entry(self.name))
        combo = ttk.Combobox(self, textvariable=self.blood, values=BLOOD_TYPES, state="readonly", width=10)
        self._add(1, "Blood type", combo)
        self._add(2, "Last donation (YYYY-MM-DD, optional)", self._entry(self.last))
        self._add(3, "Phone", self._entry(self.phone))

    def _entry(self, var):
        return tk.Entry(self, textvariable=var, width=32, font=T.F_BODY, relief="flat", bg="#F4F7F9",
                        highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY)

    def _add(self, row, text, widget):
        tk.Label(self, text=text, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").grid(
            row=row * 2, column=0, sticky="w", pady=(10, 2))
        widget.grid(row=row * 2 + 1, column=0, sticky="w", ipady=4)

    def values(self):
        return self.name.get(), self.blood.get(), self.last.get(), self.phone.get()

    def fill(self, d):
        self.name.set(d.get("name") or "")
        self.blood.set(d.get("blood_type") or "")
        self.last.set(d.get("last_donation") or "")
        self.phone.set(d.get("phone") or "")

    def clear(self):
        self.fill({})


# ------------------------------------------------------------------
# The five screens (tabs)
# ------------------------------------------------------------------
class RegisterTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        heading(self, "Register Donor", "Add a new donor to the blood bank.")
        self.form = DonorForm(self)
        self.form.pack(anchor="w", padx=24, pady=8)
        row = tk.Frame(self, bg=T.CARD)
        row.pack(anchor="w", padx=24, pady=(8, 0))
        make_button(row, "Register", self.submit).pack(side="left")
        make_button(row, "Clear", self.form.clear, primary=False).pack(side="left", padx=8)
        self.status = tk.Label(self, text="", bg=T.CARD, font=T.F_BODY, anchor="w")
        self.status.pack(fill="x", padx=24, pady=12)

    def submit(self):
        cleaned, err = validate(*self.form.values())
        if err:
            show(self.status, err, ok=False)
            return
        res = _write(add_donor, *cleaned)
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Donor registered" if ok else "Failed"), ok)
        if ok:
            self.form.clear()
            self.page.refresh_data()

    def reload(self, rows):
        pass


class ViewTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        heading(self, "View Donors", "All registered donors.")
        top = tk.Frame(self, bg=T.CARD)
        top.pack(fill="x", padx=24, pady=(8, 8))
        self.count = tk.Label(top, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY)
        self.count.pack(side="left")
        make_button(top, "Refresh", page.refresh_data, primary=False).pack(side="right")
        self.table = DonorTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def reload(self, rows):
        self.table.load(rows)
        self.count.config(text=f"{len(rows)} donor(s)")


class SearchTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.rows = []
        heading(self, "Search Donor", "Search by name or phone, and optionally filter by blood type.")
        bar = tk.Frame(self, bg=T.CARD)
        bar.pack(fill="x", padx=24, pady=(10, 8))
        self.query = tk.StringVar()
        entry = tk.Entry(bar, textvariable=self.query, width=30, font=T.F_BODY, relief="flat", bg="#F4F7F9",
                         highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY)
        entry.pack(side="left", ipady=4)
        entry.bind("<Return>", lambda e: self.search())
        self.blood = tk.StringVar(value="All")
        ttk.Combobox(bar, textvariable=self.blood, values=["All"] + BLOOD_TYPES,
                     state="readonly", width=7).pack(side="left", padx=8)
        make_button(bar, "Search", self.search).pack(side="left")
        self.count = tk.Label(self, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY, anchor="w")
        self.count.pack(fill="x", padx=24)
        self.table = DonorTable(self)
        self.table.pack(fill="both", expand=True, padx=24, pady=(4, 20))

    def search(self):
        found = filter_donors(self.rows, self.query.get(), self.blood.get())
        self.table.load(found)
        self.count.config(text=f"{len(found)} result(s)")

    def reload(self, rows):
        self.rows = rows
        self.search()


class EligibilityTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.ids = {}
        heading(self, "Donor Check / Eligibility",
                f"A donor can donate again {ELIGIBILITY_DAYS} days after the last donation.")
        row = tk.Frame(self, bg=T.CARD)
        row.pack(anchor="w", padx=24, pady=(12, 8))
        self.choice = tk.StringVar()
        self.combo = ttk.Combobox(row, textvariable=self.choice, state="readonly", width=36)
        self.combo.pack(side="left", ipady=3)
        make_button(row, "Check", self.check).pack(side="left", padx=8)
        self.verdict = tk.Label(self, text="", bg=T.CARD, font=(T.FONT, 16, "bold"), anchor="w")
        self.verdict.pack(fill="x", padx=24, pady=(14, 2))
        self.details = tk.Label(self, text="", bg=T.CARD, fg=T.TEXT, font=T.F_BODY, anchor="w", justify="left")
        self.details.pack(fill="x", padx=24)

    def check(self):
        label = self.choice.get()
        if label not in self.ids:
            self.verdict.config(text="Choose a donor first", fg=T.PRIMARY)
            self.details.config(text="")
            return
        try:
            donor = get_donor(self.ids[label])
        except Exception as e:
            self.verdict.config(text=str(e), fg=T.PRIMARY)
            self.details.config(text="")
            return
        if not donor:
            self.verdict.config(text="Donor not found", fg=T.PRIMARY)
            self.details.config(text="")
            return
        donor = dict(donor)
        try:
            ok, days, nxt = eligibility(donor.get("last_donation"))
        except ValueError:
            self.verdict.config(text="Last donation date is invalid", fg=T.PRIMARY)
            self.details.config(text="")
            return
        self.verdict.config(text="Eligible to donate" if ok else "Not eligible yet",
                            fg=T.GREEN if ok else T.PRIMARY)
        lines = [f"Name: {donor.get('name')}", f"Blood type: {donor.get('blood_type')}"]
        if days is None:
            lines.append("No previous donation recorded.")
        else:
            lines.append(f"Last donation: {donor.get('last_donation')} ({days} days ago)")
            if not ok:
                lines.append(f"Next eligible date: {nxt.isoformat()}")
        self.details.config(text="\n".join(lines))

    def reload(self, rows):
        self.ids = {f"{r['id']} - {r.get('name', '')}": r["id"] for r in rows}
        self.combo.config(values=list(self.ids))
        if self.choice.get() not in self.ids:
            self.choice.set("")


class UpdateDeleteTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        self.current = None                   # the donor row selected in the table
        heading(self, "Update / Delete Donor", "Select a donor from the table, then edit or delete.")
        body = tk.Frame(self, bg=T.CARD)
        body.pack(fill="both", expand=True, padx=24, pady=(8, 16))
        self.table = DonorTable(body, height=10)
        self.table.pack(side="left", fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", lambda e: self.on_select())
        side = tk.Frame(body, bg=T.CARD)
        side.pack(side="left", fill="y", padx=(20, 0))
        self.form = DonorForm(side)
        self.form.pack(anchor="w")
        btns = tk.Frame(side, bg=T.CARD)
        btns.pack(anchor="w", pady=(14, 0))
        make_button(btns, "Update", self.update).pack(side="left")
        make_button(btns, "Delete", self.delete, primary=False).pack(side="left", padx=8)
        self.status = tk.Label(side, text="", bg=T.CARD, font=T.F_BODY, anchor="w",
                               wraplength=260, justify="left")
        self.status.pack(fill="x", pady=10)

    def on_select(self):
        self.current = self.table.selected()
        if self.current:
            self.form.fill(self.current)
            self.status.config(text="")

    def update(self):
        if not self.current:
            show(self.status, "Select a donor first", ok=False)
            return
        cleaned, err = validate(*self.form.values())
        if err:
            show(self.status, err, ok=False)
            return
        res = _write(update_donor, int(self.current["id"]), *cleaned)
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Donor updated" if ok else "Failed"), ok)
        if ok:
            self.page.refresh_data()

    def delete(self):
        if not self.current:
            show(self.status, "Select a donor first", ok=False)
            return
        if not messagebox.askyesno("Delete donor", f"Delete {self.current.get('name')}?"):
            return
        res = _write(delete_donor, int(self.current["id"]))
        ok = bool(res.get("success"))
        # backend refuses to delete a donor who already has blood units - its message is shown here
        show(self.status, res.get("message") or ("Donor deleted" if ok else "Failed"), ok)
        if ok:
            self.current = None
            self.form.clear()
            self.page.refresh_data()

    def reload(self, rows):
        self.table.load(rows)
        self.current = None


# ------------------------------------------------------------------
# The page main.py loads
# ------------------------------------------------------------------
class DonorsPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=T.BG)
        self.app = app
        self._style()
        self.banner = tk.Label(self, text="", bg=T.BG, fg=T.PRIMARY, font=T.F_SMALL, anchor="w")
        self.banner.pack(fill="x")
        card = tk.Frame(self, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.nb = ttk.Notebook(card, style="Donor.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabs = []
        for title, cls in (("Register Donor", RegisterTab), ("View Donors", ViewTab),
                           ("Search Donor", SearchTab), ("Eligibility Check", EligibilityTab),
                           ("Update / Delete", UpdateDeleteTab)):
            tab = cls(self.nb, self)
            self.nb.add(tab, text=f"  {title}  ")
            self.tabs.append(tab)

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Donor.TNotebook", background=T.CARD, borderwidth=0)
        s.configure("Donor.TNotebook.Tab", padding=(14, 8), font=T.F_BODY,
                    background="#F4F7F9", foreground=T.MUTED, borderwidth=0)
        s.map("Donor.TNotebook.Tab", background=[("selected", T.PRIMARY_LIGHT)],
              foreground=[("selected", T.PRIMARY)])
        s.configure("Treeview", rowheight=28, font=T.F_BODY, background=T.CARD,
                    fieldbackground=T.CARD, foreground=T.TEXT, bordercolor=T.BORDER)
        s.configure("Treeview.Heading", font=(T.FONT, 10, "bold"), background="#F4F7F9",
                    foreground=T.TEXT, relief="flat")
        s.map("Treeview", background=[("selected", T.PRIMARY_LIGHT)],
              foreground=[("selected", T.PRIMARY)])

    def refresh_data(self):
        """Reload donors from the backend and give them to every tab."""
        rows, err = _load_all()
        if err:
            self.banner.config(text=f"Could not load donors: {err}")
        elif not BACKEND:
            self.banner.config(text="Demo mode: donor_db.py not found, data is temporary.")
        else:
            self.banner.config(text="")
        for tab in self.tabs:
            tab.reload(rows)

    def refresh(self):                      # called by main.py every time the page opens
        self.refresh_data()


# ------------------------------------------------------------------
# Run this file alone to test the page without main.py:  python donors_page.py
# ------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Donors Management")
    root.geometry("1000x650")
    root.configure(bg=T.BG)
    page = DonorsPage(root, root)
    page.pack(fill="both", expand=True, padx=24, pady=24)
    page.refresh()
    root.mainloop()
