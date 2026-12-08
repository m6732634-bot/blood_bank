"""
Blood Units & Stock page (Member 2).

Plugs into main.py automatically:  "Stock": ("stock_page", "StockPage")

Screens (tabs):
    Add Blood Unit | View Blood Units | Stock Board | Filter by Blood Type |
    Update / Delete Unit | Expiry Information

Backend (blood_unit_db.py):
    add_blood_unit(donor_id, blood_type, collected, expires, barcode)          -> {"success", "message", "unit_id"}
    get_all_units()                                                            -> list[dict]
    get_units_by_type(blood_type)                                              -> list[dict]  (raises ValueError)
    update_unit(unit_id, donor_id, blood_type, collected, expires, barcode)    -> {"success", "message"}
    delete_unit(unit_id)                                                       -> {"success", "message"}
It also reads donors from donor_db.get_all_donors() to fill the donor list.

If the backend files are not found, a temporary in-memory demo backend is used so the page still runs.
"""
import re
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime, timedelta

import theme as T

LOW_STOCK_THRESHOLD = 5     # a blood type with fewer valid units than this is "low" (same rule as the dashboard)
EXPIRING_SOON_DAYS = 7      # a unit expiring within this many days is "Expiring soon"
SHELF_LIFE_DAYS = 42        # default expiry suggested when adding a unit (red cells shelf life)
BLOOD_TYPES = T.BLOOD_TYPES
DATE_FMT = "%Y-%m-%d"


def _d(offset_days):
    return (date.today() + timedelta(days=offset_days)).isoformat()


# ------------------------------------------------------------------
# Backend (real if the files exist, otherwise a small demo one)
# ------------------------------------------------------------------
try:
    from donor_db import get_all_donors
except ImportError:
    def get_all_donors():
        return [{"id": 1, "name": "Ahmed Ali", "blood_type": "O+"},
                {"id": 2, "name": "Sara Mohamed", "blood_type": "A-"},
                {"id": 3, "name": "Omar Hassan", "blood_type": "B+"}]

try:
    from blood_unit_db import add_blood_unit, get_all_units, get_units_by_type, update_unit, delete_unit
    BACKEND = True
except ImportError:
    BACKEND = False
    _FAKE = [
        {"id": 1, "donor_id": 1, "blood_type": "O+", "collected": _d(-10), "expires": _d(32), "barcode": "DEMO-001"},
        {"id": 2, "donor_id": 1, "blood_type": "O+", "collected": _d(-30), "expires": _d(12), "barcode": "DEMO-002"},
        {"id": 3, "donor_id": 1, "blood_type": "O+", "collected": _d(-38), "expires": _d(4), "barcode": "DEMO-003"},
        {"id": 4, "donor_id": 2, "blood_type": "A-", "collected": _d(-5), "expires": _d(37), "barcode": "DEMO-004"},
        {"id": 5, "donor_id": 3, "blood_type": "B+", "collected": _d(-20), "expires": _d(22), "barcode": "DEMO-005"},
        {"id": 6, "donor_id": 3, "blood_type": "B+", "collected": _d(-50), "expires": _d(-8), "barcode": "DEMO-006"},
    ]

    def add_blood_unit(donor_id, blood_type, collected, expires, barcode):
        if any(u["barcode"] == barcode for u in _FAKE):
            return {"success": False, "message": "Barcode already exists."}
        new_id = max([u["id"] for u in _FAKE], default=0) + 1
        _FAKE.append({"id": new_id, "donor_id": donor_id, "blood_type": blood_type,
                      "collected": collected, "expires": expires, "barcode": barcode})
        return {"success": True, "message": "Blood unit added successfully.", "unit_id": new_id}

    def get_all_units():
        return [dict(u) for u in _FAKE]

    def get_units_by_type(blood_type):
        if blood_type not in BLOOD_TYPES:
            raise ValueError("Invalid blood type.")
        return [dict(u) for u in _FAKE if u["blood_type"] == blood_type]

    def update_unit(unit_id, donor_id, blood_type, collected, expires, barcode):
        if any(u["barcode"] == barcode and u["id"] != unit_id for u in _FAKE):
            return {"success": False, "message": "Barcode already belongs to another unit."}
        for u in _FAKE:
            if u["id"] == unit_id:
                u.update(donor_id=donor_id, blood_type=blood_type, collected=collected,
                         expires=expires, barcode=barcode)
                return {"success": True, "message": "Blood unit updated successfully."}
        return {"success": False, "message": "Blood unit not found."}

    def delete_unit(unit_id):
        before = len(_FAKE)
        _FAKE[:] = [u for u in _FAKE if u["id"] != unit_id]
        if len(_FAKE) == before:
            return {"success": False, "message": "Blood unit not found."}
        return {"success": True, "message": "Blood unit deleted successfully."}


def _write(fn, *args):
    """Run add/update/delete safely. Always returns {'success': bool, 'message': str}."""
    try:
        res = fn(*args)
    except Exception as e:
        return {"success": False, "message": str(e)}
    if isinstance(res, dict):
        return res
    return {"success": bool(res), "message": ""}


def _load(fn, *args):
    """Run a read function -> (list of dict rows, error text). Never raises."""
    try:
        rows = []
        for r in fn(*args) or []:
            d = dict(r)                       # works for dict and sqlite3.Row
            d.setdefault("id", d.get("unit_id"))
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


def unit_status(expires, today=None):
    """-> (status, days_left). status: 'Expired' | 'Expiring soon' | 'OK' | 'Unknown'."""
    today = today or date.today()
    try:
        exp = parse_date(expires)
    except ValueError:
        exp = None
    if exp is None:
        return "Unknown", None
    days = (exp - today).days
    if days < 0:
        return "Expired", days
    if days <= EXPIRING_SOON_DAYS:
        return "Expiring soon", days
    return "OK", days


def stock_counts(units, today=None):
    """{'A+': {'valid': n, 'expiring': n, 'expired': n}, ...} for all 8 types. Expired units are not 'valid'."""
    out = {t: {"valid": 0, "expiring": 0, "expired": 0} for t in BLOOD_TYPES}
    for u in units:
        t = u.get("blood_type")
        if t not in out:
            continue
        status, _ = unit_status(u.get("expires"), today)
        if status == "Expired":
            out[t]["expired"] += 1
        else:
            out[t]["valid"] += 1
            if status == "Expiring soon":
                out[t]["expiring"] += 1
    return out


def parse_donor_id(text):
    """'12 - Ahmed' -> 12, '12' -> 12, anything else -> None."""
    m = re.match(r"\s*(\d+)", text or "")
    return int(m.group(1)) if m else None


def validate_unit(donor_text, blood_type, collected, expires, barcode, donor_types=None):
    """-> ((donor_id, blood_type, collected, expires, barcode), '') or (None, 'error message')."""
    donor_id = parse_donor_id(donor_text)
    if not donor_id:
        return None, "Choose a donor (or type the donor ID)"
    if blood_type not in BLOOD_TYPES:
        return None, "Please choose a blood type"
    if donor_types and donor_id in donor_types and donor_types[donor_id] != blood_type:
        return None, f"Blood type must match the donor's type ({donor_types[donor_id]})"
    try:
        c, e = parse_date(collected), parse_date(expires)
    except ValueError:
        return None, "Dates must be YYYY-MM-DD (e.g. 2026-03-25)"
    if c is None or e is None:
        return None, "Collected and expiry dates are required"
    if c > date.today():
        return None, "Collected date can't be in the future"
    if e <= c:
        return None, "Expiry date must be after the collected date"
    barcode = barcode.strip()
    if not barcode:
        return None, "Barcode is required"
    return (donor_id, blood_type, c.isoformat(), e.isoformat(), barcode), ""


# ------------------------------------------------------------------
# Small GUI helpers
# ------------------------------------------------------------------
def make_button(parent, text, command, primary=True):
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0, cursor="hand2",
                     font=(T.FONT, 10, "bold"), padx=18, pady=8,
                     bg=T.PRIMARY if primary else "#EEF2F6",
                     fg="white" if primary else T.TEXT,
                     activebackground=T.PRIMARY_DARK if primary else "#DDE4EA",
                     activeforeground="white" if primary else T.TEXT)


def show(label, text, ok=True):
    label.config(text=text, fg=T.GREEN if ok else T.PRIMARY)


def heading(parent, title, subtitle=""):
    tk.Label(parent, text=title, bg=T.CARD, fg=T.TEXT, font=T.F_H2, anchor="w").pack(fill="x", padx=24, pady=(20, 2))
    if subtitle:
        tk.Label(parent, text=subtitle, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").pack(fill="x", padx=24)


COLUMNS = {"id": ("ID", 50), "donor_id": ("Donor", 60), "blood_type": ("Blood", 60),
           "collected": ("Collected", 95), "expires": ("Expires", 95), "barcode": ("Barcode", 130),
           "days_left": ("Days Left", 80), "status": ("Status", 110)}


class UnitTable(tk.Frame):
    """Table of blood units. 'status' and 'days_left' are calculated from `expires`."""

    def __init__(self, parent, cols, height=12):
        super().__init__(parent, bg=T.CARD)
        self.cols = list(cols)
        self._rows = {}
        self.tree = ttk.Treeview(self, columns=self.cols, show="headings", height=height, selectmode="browse")
        for c in self.cols:
            title, width = COLUMNS[c]
            self.tree.heading(c, text=title)
            self.tree.column(c, width=width, anchor="w")
        self.tree.tag_configure("Expired", foreground=T.PRIMARY)
        self.tree.tag_configure("Expiring soon", foreground=T.ORANGE)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def load(self, units):
        self.tree.delete(*self.tree.get_children())
        self._rows = {}
        for u in units:
            status, days = unit_status(u.get("expires"))
            row = dict(u, status=status, days_left="" if days is None else days)
            iid = str(u.get("id"))
            self._rows[iid] = u                   # keep the real row (Treeview would mangle some values)
            vals = ["" if row.get(c) is None else row.get(c) for c in self.cols]
            self.tree.insert("", "end", iid=iid, values=vals, tags=(status,))

    def selected(self):
        sel = self.tree.selection()
        return self._rows.get(sel[0]) if sel else None


class UnitForm(tk.Frame):
    """The 5 input fields shared by Add and Update."""

    def __init__(self, parent):
        super().__init__(parent, bg=T.CARD)
        self.donor, self.blood = tk.StringVar(), tk.StringVar()
        self.collected, self.expires, self.barcode = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.labels, self.types = {}, {}          # donor id -> "id - name" / donor id -> blood type
        self.donor_box = ttk.Combobox(self, textvariable=self.donor, width=34)
        self.donor_box.bind("<<ComboboxSelected>>", lambda e: self._pick_donor())
        self._add(0, "Donor (pick one, or type the donor ID)", self.donor_box)
        self._add(1, "Blood type", ttk.Combobox(self, textvariable=self.blood, values=BLOOD_TYPES,
                                                state="readonly", width=10))
        self._add(2, "Collected (YYYY-MM-DD)", self._entry(self.collected))
        self._add(3, f"Expires (YYYY-MM-DD) - suggested {SHELF_LIFE_DAYS} days after collection",
                  self._entry(self.expires))
        self._add(4, "Barcode (must be unique)", self._entry(self.barcode))
        self.clear()

    def _entry(self, var):
        return tk.Entry(self, textvariable=var, width=34, font=T.F_BODY, relief="flat", bg="#F4F7F9",
                        highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY)

    def _add(self, row, text, widget):
        tk.Label(self, text=text, bg=T.CARD, fg=T.MUTED, font=T.F_SMALL, anchor="w").grid(
            row=row * 2, column=0, sticky="w", pady=(10, 2))
        widget.grid(row=row * 2 + 1, column=0, sticky="w", ipady=4)

    def set_donors(self, donors):
        self.labels = {d["id"]: f'{d["id"]} - {d.get("name", "")}' for d in donors if d.get("id") is not None}
        self.types = {d["id"]: d.get("blood_type") for d in donors if d.get("id") is not None}
        self.donor_box.config(values=list(self.labels.values()))

    def _pick_donor(self):
        t = self.types.get(parse_donor_id(self.donor.get()))
        if t:
            self.blood.set(t)                     # a unit has the same blood type as its donor

    def values(self):
        return (self.donor.get(), self.blood.get(), self.collected.get(), self.expires.get(), self.barcode.get())

    def fill(self, u):
        did = u.get("donor_id")
        self.donor.set(self.labels.get(did, "" if did is None else str(did)))
        self.blood.set(u.get("blood_type") or "")
        self.collected.set(u.get("collected") or "")
        self.expires.set(u.get("expires") or "")
        self.barcode.set(u.get("barcode") or "")

    def clear(self):
        self.donor.set("")
        self.blood.set("")
        self.collected.set(date.today().isoformat())
        self.expires.set(_d(SHELF_LIFE_DAYS))
        self.barcode.set("")


# ------------------------------------------------------------------
# The six screens (tabs). Each tab has reload(units) called by the page.
# ------------------------------------------------------------------
class AddTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        heading(self, "Add Blood Unit", "Register a new blood bag collected from a donor.")
        self.form = UnitForm(self)
        self.form.pack(anchor="w", padx=24, pady=8)
        row = tk.Frame(self, bg=T.CARD)
        row.pack(anchor="w", padx=24, pady=(8, 0))
        make_button(row, "Add Unit", self.submit).pack(side="left")
        make_button(row, "Generate Barcode", self.gen_barcode, primary=False).pack(side="left", padx=8)
        make_button(row, "Clear", self.form.clear, primary=False).pack(side="left")
        self.status = tk.Label(self, text="", bg=T.CARD, font=T.F_BODY, anchor="w")
        self.status.pack(fill="x", padx=24, pady=12)

    def gen_barcode(self):
        self.form.barcode.set("BU-" + datetime.now().strftime("%y%m%d%H%M%S"))

    def submit(self):
        cleaned, err = validate_unit(*self.form.values(), donor_types=self.form.types)
        if err:
            show(self.status, err, ok=False)
            return
        res = _write(add_blood_unit, *cleaned)
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Blood unit added" if ok else "Failed"), ok)
        if ok:
            self.form.clear()
            self.page.refresh_data()

    def reload(self, units):
        self.form.set_donors(self.page.donors)


class ViewTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        heading(self, "View Blood Units", "All blood units in the bank (expired ones are in red).")
        top = tk.Frame(self, bg=T.CARD)
        top.pack(fill="x", padx=24, pady=(8, 8))
        self.count = tk.Label(top, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY)
        self.count.pack(side="left")
        make_button(top, "Refresh", page.refresh_data, primary=False).pack(side="right")
        self.table = UnitTable(self, ["id", "donor_id", "blood_type", "collected", "expires", "barcode", "status"])
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def reload(self, units):
        self.table.load(units)
        self.count.config(text=f"{len(units)} unit(s)")


class BoardTab(tk.Frame):
    """Stock Board: one tile per blood type with the number of valid (not expired) units."""

    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        heading(self, "Stock Board", f"Valid units per blood type. Red = fewer than {LOW_STOCK_THRESHOLD} units.")
        self.summary = tk.Label(self, text="", bg=T.CARD, fg=T.TEXT, font=T.F_BODY, anchor="w")
        self.summary.pack(fill="x", padx=24, pady=(10, 4))
        grid = tk.Frame(self, bg=T.CARD)
        grid.pack(fill="both", expand=True, padx=24, pady=(4, 20))
        self.tiles = {}
        for i, bt in enumerate(BLOOD_TYPES):
            tile = tk.Frame(grid, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
            tile.grid(row=i // 4, column=i % 4, sticky="nsew", padx=6, pady=6)
            grid.columnconfigure(i % 4, weight=1, uniform="tile")
            grid.rowconfigure(i // 4, weight=1)
            kind = tk.Label(tile, text=bt, bg=T.CARD, fg=T.PRIMARY, font=(T.FONT, 14, "bold"))
            kind.pack(pady=(14, 0))
            num = tk.Label(tile, text="0", bg=T.CARD, fg=T.TEXT, font=T.F_BIG)
            num.pack()
            tk.Label(tile, text="Units", bg=T.CARD, fg=T.MUTED, font=T.F_SMALL).pack()
            note = tk.Label(tile, text="", bg=T.CARD, fg=T.ORANGE, font=T.F_SMALL)
            note.pack(pady=(2, 12))
            self.tiles[bt] = (tile, kind, num, note)

    def reload(self, units):
        counts = stock_counts(units)
        for bt, (tile, kind, num, note) in self.tiles.items():
            c = counts[bt]
            low = c["valid"] < LOW_STOCK_THRESHOLD
            bg = T.PRIMARY_LIGHT if low else T.CARD
            for w in (tile, kind, num, note):
                w.config(bg=bg)
            num.config(text=str(c["valid"]), fg=T.PRIMARY if low else T.TEXT)
            for w in tile.winfo_children():
                w.config(bg=bg)
            note.config(text=f'{c["expiring"]} expiring soon' if c["expiring"] else "")
        total = sum(c["valid"] for c in counts.values())
        soon = sum(c["expiring"] for c in counts.values())
        gone = sum(c["expired"] for c in counts.values())
        low_n = sum(1 for c in counts.values() if c["valid"] < LOW_STOCK_THRESHOLD)
        self.summary.config(text=f"Valid units: {total}   |   Expiring within {EXPIRING_SOON_DAYS} days: {soon}"
                                 f"   |   Expired: {gone}   |   Low stock types: {low_n}")


class FilterTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        heading(self, "Filter by Blood Type", "Show only the units of one blood type.")
        bar = tk.Frame(self, bg=T.CARD)
        bar.pack(fill="x", padx=24, pady=(10, 8))
        self.blood = tk.StringVar()
        box = ttk.Combobox(bar, textvariable=self.blood, values=BLOOD_TYPES, state="readonly", width=8)
        box.pack(side="left", ipady=3)
        box.bind("<<ComboboxSelected>>", lambda e: self.run())
        make_button(bar, "Show", self.run).pack(side="left", padx=8)
        self.count = tk.Label(self, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY, anchor="w")
        self.count.pack(fill="x", padx=24)
        self.table = UnitTable(self, ["id", "donor_id", "blood_type", "collected", "expires", "barcode", "status"])
        self.table.pack(fill="both", expand=True, padx=24, pady=(4, 20))

    def run(self):
        bt = self.blood.get()
        if not bt:
            self.count.config(text="Choose a blood type first", fg=T.PRIMARY)
            return
        rows, err = _load(get_units_by_type, bt)
        if err:
            self.count.config(text=err, fg=T.PRIMARY)
            self.table.load([])
            return
        valid = sum(1 for u in rows if unit_status(u.get("expires"))[0] != "Expired")
        self.table.load(rows)
        self.count.config(text=f"{len(rows)} unit(s) of {bt}: {valid} valid, {len(rows) - valid} expired", fg=T.MUTED)

    def reload(self, units):
        if self.blood.get():
            self.run()


class UpdateDeleteTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.page = page
        self.current = None                       # the unit selected in the table
        heading(self, "Update / Delete Unit", "Select a unit from the table, then edit or delete it.")
        body = tk.Frame(self, bg=T.CARD)
        body.pack(fill="both", expand=True, padx=24, pady=(8, 16))
        self.table = UnitTable(body, ["id", "donor_id", "blood_type", "collected", "expires", "barcode"], height=10)
        self.table.pack(side="left", fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", lambda e: self.on_select())
        side = tk.Frame(body, bg=T.CARD)
        side.pack(side="left", fill="y", padx=(20, 0))
        self.form = UnitForm(side)
        self.form.pack(anchor="w")
        btns = tk.Frame(side, bg=T.CARD)
        btns.pack(anchor="w", pady=(14, 0))
        make_button(btns, "Update", self.update).pack(side="left")
        make_button(btns, "Delete", self.delete, primary=False).pack(side="left", padx=8)
        self.status = tk.Label(side, text="", bg=T.CARD, font=T.F_BODY, anchor="w", wraplength=280, justify="left")
        self.status.pack(fill="x", pady=10)

    def on_select(self):
        self.current = self.table.selected()
        if self.current:
            self.form.fill(self.current)
            self.status.config(text="")

    def update(self):
        if not self.current:
            show(self.status, "Select a unit first", ok=False)
            return
        cleaned, err = validate_unit(*self.form.values(), donor_types=self.form.types)
        if err:
            show(self.status, err, ok=False)
            return
        res = _write(update_unit, int(self.current["id"]), *cleaned)
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Blood unit updated" if ok else "Failed"), ok)
        if ok:
            self.page.refresh_data()

    def delete(self):
        if not self.current:
            show(self.status, "Select a unit first", ok=False)
            return
        if not messagebox.askyesno("Delete unit", f"Delete unit {self.current.get('barcode')}?"):
            return
        res = _write(delete_unit, int(self.current["id"]))
        ok = bool(res.get("success"))
        show(self.status, res.get("message") or ("Blood unit deleted" if ok else "Failed"), ok)
        if ok:
            self.current = None
            self.form.clear()
            self.page.refresh_data()

    def reload(self, units):
        self.form.set_donors(self.page.donors)
        self.table.load(units)
        self.current = None


class ExpiryTab(tk.Frame):
    def __init__(self, parent, page):
        super().__init__(parent, bg=T.CARD)
        self.units = []
        heading(self, "Expiry Information",
                f"Sorted by expiry date. 'Expiring soon' = within {EXPIRING_SOON_DAYS} days.")
        bar = tk.Frame(self, bg=T.CARD)
        bar.pack(fill="x", padx=24, pady=(10, 8))
        self.show_what = tk.StringVar(value="All")
        box = ttk.Combobox(bar, textvariable=self.show_what, values=["All", "Expired", "Expiring soon", "OK"],
                           state="readonly", width=14)
        box.pack(side="left", ipady=3)
        box.bind("<<ComboboxSelected>>", lambda e: self.apply())
        self.count = tk.Label(bar, text="", bg=T.CARD, fg=T.MUTED, font=T.F_BODY)
        self.count.pack(side="left", padx=12)
        self.table = UnitTable(self, ["id", "blood_type", "barcode", "expires", "days_left", "status"])
        self.table.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def apply(self):
        want = self.show_what.get()
        rows = [u for u in self.units if want == "All" or unit_status(u.get("expires"))[0] == want]
        rows.sort(key=lambda u: str(u.get("expires") or ""))
        self.table.load(rows)
        self.count.config(text=f"{len(rows)} unit(s)")

    def reload(self, units):
        self.units = units
        self.apply()


# ------------------------------------------------------------------
# The page main.py loads
# ------------------------------------------------------------------
class StockPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=T.BG)
        self.app = app
        self.donors = []
        self._style()
        self.banner = tk.Label(self, text="", bg=T.BG, fg=T.PRIMARY, font=T.F_SMALL, anchor="w")
        self.banner.pack(fill="x")
        card = tk.Frame(self, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.nb = ttk.Notebook(card, style="Stock.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabs = []
        for title, cls in (("Add Unit", AddTab), ("View Units", ViewTab), ("Stock Board", BoardTab),
                           ("Filter by Type", FilterTab), ("Update / Delete", UpdateDeleteTab),
                           ("Expiry Info", ExpiryTab)):
            tab = cls(self.nb, self)
            self.nb.add(tab, text=f"  {title}  ")
            self.tabs.append(tab)

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Stock.TNotebook", background=T.CARD, borderwidth=0)
        s.configure("Stock.TNotebook.Tab", padding=(12, 8), font=T.F_BODY,
                    background="#F4F7F9", foreground=T.MUTED, borderwidth=0)
        s.map("Stock.TNotebook.Tab", background=[("selected", T.PRIMARY_LIGHT)],
              foreground=[("selected", T.PRIMARY)])
        s.configure("Treeview", rowheight=28, font=T.F_BODY, background=T.CARD,
                    fieldbackground=T.CARD, foreground=T.TEXT, bordercolor=T.BORDER)
        s.configure("Treeview.Heading", font=(T.FONT, 10, "bold"), background="#F4F7F9",
                    foreground=T.TEXT, relief="flat")
        s.map("Treeview", background=[("selected", T.PRIMARY_LIGHT)],
              foreground=[("selected", T.PRIMARY)])

    def refresh_data(self):
        """Reload units (and donors) from the backend and give them to every tab."""
        units, err = _load(get_all_units)
        self.donors, _ = _load(get_all_donors)
        if err:
            self.banner.config(text=f"Could not load blood units: {err}")
        elif not BACKEND:
            self.banner.config(text="Demo mode: blood_unit_db.py not found, data is temporary.")
        else:
            self.banner.config(text="")
        for tab in self.tabs:
            tab.reload(units)

    def refresh(self):                            # called by main.py every time the page opens
        self.refresh_data()


# ------------------------------------------------------------------
# Run this file alone to test the page without main.py:  python stock_page.py
# ------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Blood Units & Stock")
    root.geometry("1000x650")
    root.configure(bg=T.BG)
    page = StockPage(root, root)
    page.pack(fill="both", expand=True, padx=24, pady=24)
    page.refresh()
    root.mainloop()
