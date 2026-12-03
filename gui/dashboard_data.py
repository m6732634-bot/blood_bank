"""Dashboard numbers (Member 4) - NO tkinter in this file, so it is easy to test:

    python dashboard_data.py        # prints the snapshot of the real database

load_snapshot() reads the three database modules and returns one plain dict that
dashboard_page.py only has to display. If one source fails, the others still load and the
problem is added to snapshot["errors"] (the page shows it as an alert instead of crashing).

Backend functions used:
    donor_db.get_all_donors()          -> list[dict]  (id, name, blood_type, last_donation, phone)
    blood_unit_db.get_all_units()      -> list[dict]  (id, donor_id, blood_type, collected, expires, barcode)
    request_db.get_all_requests()      -> list[dict]  (id, hospital, blood_type, units, status, urgent)
"""
from datetime import date, datetime

BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
LOW_STOCK_LIMIT = 5          # keep equal to theme.LOW_STOCK_LIMIT (fewer units per blood type = low stock)
EXPIRY_WARN_DAYS = 7         # unit expires within this many days = "expiring soon"
OPEN_STATUSES = ("Pending", "Approved")   # requests that still need blood


def _parse_date(text):
    try:
        return datetime.strptime(str(text), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _read(loader, label, errors):
    """Run one get_all_* function. Never raises: returns [] and records the error text."""
    try:
        return [dict(r) for r in (loader() or [])]
    except Exception as e:                      # noqa: BLE001 - the dashboard must keep working
        errors.append(f"Could not read {label}: {e}")
        return []


def load_snapshot(today=None):
    today = today or date.today()
    errors = []

    try:
        from donor_db import get_all_donors
        donors = _read(get_all_donors, "donors", errors)
    except ImportError as e:
        donors = []
        errors.append(f"donor_db.py not available: {e}")

    try:
        from blood_unit_db import get_all_units
        units = _read(get_all_units, "blood units", errors)
    except ImportError as e:
        units = []
        errors.append(f"blood_unit_db.py not available: {e}")

    try:
        from request_db import get_all_requests
        requests = _read(get_all_requests, "requests", errors)
    except ImportError as e:
        requests = []
        errors.append(f"request_db.py not available: {e}")

    return build_snapshot(donors, units, requests, errors, today)


def build_snapshot(donors, units, requests, errors=None, today=None):
    """Pure calculation from three lists of dicts (this is what the tests call)."""
    today = today or date.today()
    errors = list(errors or [])

    # ---- blood units: available = not expired yet -----------------------------
    stock = {bt: 0 for bt in BLOOD_TYPES}
    expired = 0
    expiring_soon = 0
    for u in units:
        exp = _parse_date(u.get("expires"))
        if exp is None:
            continue
        if exp < today:
            expired += 1
            continue
        if u.get("blood_type") in stock:
            stock[u["blood_type"]] += 1
        if (exp - today).days <= EXPIRY_WARN_DAYS:
            expiring_soon += 1
    available = sum(stock.values())

    low_types = [bt for bt in BLOOD_TYPES if 0 < stock[bt] < LOW_STOCK_LIMIT]
    empty_types = [bt for bt in BLOOD_TYPES if stock[bt] == 0]

    # ---- requests -------------------------------------------------------------
    pending = [r for r in requests if r.get("status") == "Pending"]
    urgent_pending = [r for r in pending if r.get("urgent")]
    demand = {bt: 0 for bt in BLOOD_TYPES}          # units wanted by open requests
    for r in requests:
        if r.get("status") in OPEN_STATUSES and r.get("blood_type") in demand:
            demand[r["blood_type"]] += int(r.get("units") or 0)
    shortages = [(bt, demand[bt], stock[bt]) for bt in BLOOD_TYPES if demand[bt] > stock[bt]]

    # ---- alerts: (level, text) with level danger | warning ---------------------
    alerts = []
    for msg in errors:
        alerts.append(("danger", msg))
    if expired:
        alerts.append(("danger", f"{expired} expired blood unit(s) still in the database"))
    if urgent_pending:
        alerts.append(("danger", f"{len(urgent_pending)} urgent request(s) waiting for approval"))
    for bt, need, have in shortages:
        alerts.append(("danger", f"Not enough {bt}: requests need {need}, stock has {have}"))
    if empty_types and len(empty_types) < len(BLOOD_TYPES):
        alerts.append(("danger", "Out of stock: " + ", ".join(empty_types)))
    elif empty_types:
        alerts.append(("warning", "No blood units in stock yet"))
    if low_types:
        alerts.append(("warning", f"Low stock (under {LOW_STOCK_LIMIT}): " + ", ".join(low_types)))
    if expiring_soon:
        alerts.append(("warning", f"{expiring_soon} unit(s) expire within {EXPIRY_WARN_DAYS} days"))

    # ---- recent activity: newest first, no timestamps in the DB so we use ids/dates
    recent = []
    for r in sorted(requests, key=lambda x: x.get("id") or 0, reverse=True)[:4]:
        flag = "URGENT " if r.get("urgent") else ""
        recent.append({
            "kind": "Request",
            "text": f"{flag}{r.get('hospital')} needs {r.get('units')} x {r.get('blood_type')}",
            "detail": r.get("status", ""),
            "status": r.get("status"),
        })
    for u in sorted(units, key=lambda x: (x.get("collected") or "", x.get("id") or 0), reverse=True)[:3]:
        recent.append({
            "kind": "Unit",
            "text": f"{u.get('blood_type')} unit collected (donor #{u.get('donor_id')})",
            "detail": u.get("collected", ""),
            "status": None,
        })
    for d in sorted(donors, key=lambda x: x.get("id") or 0, reverse=True)[:3]:
        recent.append({
            "kind": "Donor",
            "text": f"{d.get('name')} registered ({d.get('blood_type')})",
            "detail": f"#{d.get('id')}",
            "status": None,
        })

    return {
        "today": today,
        "total_donors": len(donors),
        "available_units": available,
        "expired_units": expired,
        "expiring_soon": expiring_soon,
        "total_requests": len(requests),
        "pending_requests": len(pending),
        "urgent_pending": len(urgent_pending),
        "stock": stock,
        "low_types": low_types,
        "empty_types": empty_types,
        "low_stock_count": len(low_types) + len(empty_types),
        "demand": demand,
        "shortages": shortages,
        "alerts": alerts,
        "recent": recent,
        "errors": errors,
    }


if __name__ == "__main__":
    import pprint
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    for sub in ("database", "gui"):
        sys.path.insert(0, str(root / sub))
    pprint.pprint(load_snapshot())
