import sqlite3
from datetime import date

from database.connection import get_connection


# ==========================================
# 1. Blood Types Compatibility
# ==========================================

# Compatible donor blood types for each recipient type.
# This matrix is for red blood cell (RBC) transfusions.

BLOOD_COMPATIBILITY = {
    "A+": ["A+", "A-", "O+", "O-"],
    "A-": ["A-", "O-"],
    "B+": ["B+", "B-", "O+", "O-"],
    "B-": ["B-", "O-"],
    "AB+": ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"],
    "AB-": ["A-", "B-", "AB-", "O-"],
    "O+": ["O+", "O-"],
    "O-": ["O-"]
}


# ==========================================
# 2. Get All Blood Units
# ==========================================

def get_all_units():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            ORDER BY collected ASC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


# ==========================================
# 3. Get Available Units By Blood Type
# ==========================================

def get_units_by_type(blood_type):

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            WHERE blood_type = ?
            AND status = 'available'
            AND expires >= ?
            ORDER BY collected ASC
        """, (blood_type.upper(), date.today().isoformat()))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


# ==========================================
# 4. Get Stock By Blood Type
# ==========================================

def get_stock_by_type():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                blood_type,
                COUNT(*) AS total_units
            FROM Blood_Units
            WHERE status = 'available'
            AND expires >= ?
            GROUP BY blood_type
        """, (date.today().isoformat(),))

        stock = {
            blood_type: 0
            for blood_type in BLOOD_COMPATIBILITY
        }

        for row in cursor.fetchall():
            stock[row["blood_type"]] = row["total_units"]

        return stock

    finally:
        conn.close()


# ==========================================
# 5. Get Expired Units
# ==========================================

def get_expired_units():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            WHERE expires < ?
            AND status = 'available'
            ORDER BY expires ASC
        """, (date.today().isoformat(),))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


# ==========================================
# 6. Find Compatible Blood Units
# ==========================================

def find_matching_units(recipient_blood_type, units_needed=1):

    recipient_blood_type = recipient_blood_type.upper()

    if recipient_blood_type not in BLOOD_COMPATIBILITY:
        raise ValueError("Invalid recipient blood type")

    if not isinstance(units_needed, int) or isinstance(units_needed, bool) or units_needed <= 0:
        raise ValueError("units_needed must be a positive integer")

    compatible_types = BLOOD_COMPATIBILITY[recipient_blood_type]

    placeholders = ",".join("?" for _ in compatible_types)

    conn = get_connection()

    try:
        cursor = conn.cursor()

        query = f"""
            SELECT *
            FROM Blood_Units
            WHERE blood_type IN ({placeholders})
            AND status = 'available'
            AND expires >= ?
            ORDER BY collected ASC
            LIMIT ?
        """

        cursor.execute(
            query,
            (*compatible_types, date.today().isoformat(), units_needed)
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


# ==========================================
# 7. Issue Oldest Blood Unit (FIFO)
# ==========================================

def issue_oldest_unit(recipient_blood_type):

    recipient_blood_type = recipient_blood_type.upper()

    if recipient_blood_type not in BLOOD_COMPATIBILITY:
        raise ValueError("Invalid recipient blood type")

    compatible_types = BLOOD_COMPATIBILITY[recipient_blood_type]

    placeholders = ",".join("?" for _ in compatible_types)

    conn = get_connection()

    try:
        cursor = conn.cursor()

        # Lock the transaction before selecting a unit.
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(f"""
            SELECT id, blood_type, barcode, collected, expires
            FROM Blood_Units
            WHERE blood_type IN ({placeholders})
            AND status = 'available'
            AND expires >= ?
            ORDER BY collected ASC, id ASC
            LIMIT 1
        """, (*compatible_types, date.today().isoformat()))

        unit = cursor.fetchone()

        if unit is None:
            conn.rollback()

            return {
                "success": False,
                "message": "No compatible blood units available",
                "unit": None
            }

        # Update the selected unit.
        cursor.execute("""
            UPDATE Blood_Units
            SET status = 'issued'
            WHERE id = ?
            AND status = 'available'
        """, (unit["id"],))

        if cursor.rowcount != 1:
            conn.rollback()

            return {
                "success": False,
                "message": "Could not issue the blood unit",
                "unit": None
            }

        conn.commit()

        return {
            "success": True,
            "message": "Blood unit issued successfully",
            "unit": dict(unit)
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==========================================
# 8. Issue Multiple Blood Units
# ==========================================

def issue_blood_units(recipient_blood_type, units_needed):

    recipient_blood_type = recipient_blood_type.upper()

    if recipient_blood_type not in BLOOD_COMPATIBILITY:
        raise ValueError("Invalid recipient blood type")

    if not isinstance(units_needed, int) or isinstance(units_needed, bool) or units_needed <= 0:
        raise ValueError("units_needed must be a positive integer")

    compatible_types = BLOOD_COMPATIBILITY[recipient_blood_type]

    placeholders = ",".join("?" for _ in compatible_types)

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(f"""
            SELECT id, blood_type, barcode, collected, expires
            FROM Blood_Units
            WHERE blood_type IN ({placeholders})
            AND status = 'available'
            AND expires >= ?
            ORDER BY collected ASC, id ASC
            LIMIT ?
        """, (
            *compatible_types,
            date.today().isoformat(),
            units_needed
        ))

        units = cursor.fetchall()

        # Do not issue a partial request.
        if len(units) < units_needed:

            conn.rollback()

            return {
                "success": False,
                "message": "Not enough compatible blood units",
                "issued_units": []
            }

        for unit in units:

            cursor.execute("""
                UPDATE Blood_Units
                SET status = 'issued'
                WHERE id = ?
                AND status = 'available'
            """, (unit["id"],))

            if cursor.rowcount != 1:
                raise RuntimeError("Failed to update blood unit")

        conn.commit()

        return {
            "success": True,
            "message": "All blood units issued successfully",
            "issued_units": [dict(unit) for unit in units]
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
