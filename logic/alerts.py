from datetime import date, timedelta

from database.connection import get_connection


# ==========================================
# Alert Settings
# ==========================================

LOW_STOCK_LIMIT = 5

EXPIRATION_WARNING_DAYS = 7


BLOOD_TYPES = [
    "A+", "A-",
    "B+", "B-",
    "AB+", "AB-",
    "O+", "O-"
]


# ==========================================
# 1. Check Low Stock
# ==========================================

def check_low_stock():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        today = date.today().isoformat()

        cursor.execute("""
            SELECT
                blood_type,
                COUNT(*) AS total_units
            FROM Blood_Units
            WHERE status = 'available'
            AND expires >= ?
            GROUP BY blood_type
        """, (today,))

        stock = {
            blood_type: 0
            for blood_type in BLOOD_TYPES
        }

        for row in cursor.fetchall():
            stock[row["blood_type"]] = row["total_units"]

        alerts = []

        for blood_type, quantity in stock.items():

            if quantity < LOW_STOCK_LIMIT:

                alerts.append({
                    "type": "LOW STOCK",
                    "blood_type": blood_type,
                    "quantity": quantity,
                    "message": (
                        f"Warning! {blood_type} stock is low. "
                        f"Only {quantity} units available."
                    )
                })

        return alerts

    finally:
        conn.close()


# ==========================================
# 2. Get Expiring Units
# ==========================================

def get_expiring_units(days=EXPIRATION_WARNING_DAYS):

    if not isinstance(days, int) or isinstance(days, bool) or days < 0:
        raise ValueError("days must be a non-negative integer")

    today = date.today()

    warning_date = today + timedelta(days=days)

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            WHERE status = 'available'
            AND expires >= ?
            AND expires <= ?
            ORDER BY expires ASC
        """, (
            today.isoformat(),
            warning_date.isoformat()
        ))

        units = [dict(row) for row in cursor.fetchall()]

        alerts = []

        for unit in units:

            expiry_date = date.fromisoformat(unit["expires"])

            remaining_days = (expiry_date - today).days

            alerts.append({
                "type": "EXPIRATION WARNING",
                "unit_id": unit["id"],
                "barcode": unit["barcode"],
                "blood_type": unit["blood_type"],
                "expires": unit["expires"],
                "remaining_days": remaining_days,
                "message": (
                    f"Blood unit {unit['barcode']} "
                    f"will expire in {remaining_days} days."
                )
            })

        return alerts

    finally:
        conn.close()


# ==========================================
# 3. Get Expired Units
# ==========================================

def get_expired_units():

    today = date.today().isoformat()

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            WHERE expires < ?
            AND status = 'available'
            ORDER BY expires ASC
        """, (today,))

        units = [dict(row) for row in cursor.fetchall()]

        alerts = []

        for unit in units:

            alerts.append({
                "type": "EXPIRED",
                "unit_id": unit["id"],
                "barcode": unit["barcode"],
                "blood_type": unit["blood_type"],
                "expires": unit["expires"],
                "message": (
                    f"Blood unit {unit['barcode']} "
                    f"has expired and must not be issued."
                )
            })

        return alerts

    finally:
        conn.close()


# ==========================================
# 4. Refresh Expired Units
# ==========================================

def refresh_expired_units():

    today = date.today().isoformat()

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE Blood_Units
            SET status = 'expired'
            WHERE expires < ?
            AND status = 'available'
        """, (today,))

        updated_count = cursor.rowcount

        conn.commit()

        return {
            "success": True,
            "updated_units": updated_count,
            "message": (
                f"{updated_count} expired units "
                "have been updated successfully."
            )
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==========================================
# 5. Get All Inventory Alerts
# ==========================================

def get_all_alerts():

    # Update expired units first.
    refresh_expired_units()

    low_stock_alerts = check_low_stock()

    expiring_alerts = get_expiring_units()

    expired_alerts = get_expired_units()

    return {
        "low_stock": low_stock_alerts,
        "expiring": expiring_alerts,
        "expired": expired_alerts,
        "total_alerts": (
            len(low_stock_alerts)
            + len(expiring_alerts)
            + len(expired_alerts)
        )
    }
