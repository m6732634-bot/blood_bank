
import sqlite3
from datetime import datetime

from connection import get_connection


# Supported blood types
VALID_BLOOD_TYPES = {
    "A+", "A-",
    "B+", "B-",
    "AB+", "AB-",
    "O+", "O-"
}


# ==========================================
# Validation Functions
# ==========================================

def validate_blood_type(blood_type):
    if blood_type not in VALID_BLOOD_TYPES:
        raise ValueError("Invalid blood type.")


def validate_date(date_value):
    try:
        parsed_date = datetime.strptime(date_value, "%Y-%m-%d")

        # Ensure exact YYYY-MM-DD format
        if parsed_date.strftime("%Y-%m-%d") != date_value:
            raise ValueError("Invalid date format.")

    except (ValueError, TypeError):
        raise ValueError(
            "Invalid date. Use YYYY-MM-DD format."
        )


def validate_dates(collected, expires):
    validate_date(collected)
    validate_date(expires)

    if expires <= collected:
        raise ValueError(
            "Expiration date must be later than collection date."
        )


def validate_barcode(barcode):
    if not isinstance(barcode, str) or not barcode.strip():
        raise ValueError("Barcode cannot be empty.")


def validate_id(value, field_name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"Invalid {field_name}.")


def validate_blood_unit_data(
    donor_id, blood_type, collected, expires, barcode
):
    validate_id(donor_id, "donor ID")
    validate_blood_type(blood_type)
    validate_dates(collected, expires)
    validate_barcode(barcode)


# ==========================================
# 1. Add Blood Unit
# ==========================================

def add_blood_unit(
    donor_id, blood_type, collected, expires, barcode
):
    conn = None

    try:
        validate_blood_unit_data(
            donor_id, blood_type, collected, expires, barcode
        )

        conn = get_connection()
        cursor = conn.cursor()

        # Check whether donor exists
        cursor.execute(
            "SELECT id FROM Donors WHERE id = ?",
            (donor_id,)
        )

        if cursor.fetchone() is None:
            return {
                "success": False,
                "message": "Donor does not exist."
            }

        # Insert blood unit
        cursor.execute("""
            INSERT INTO Blood_Units
            (donor_id, blood_type, collected, expires, barcode)
            VALUES (?, ?, ?, ?, ?)
        """, (
            donor_id,
            blood_type,
            collected,
            expires,
            barcode.strip()
        ))

        unit_id = cursor.lastrowid

        conn.commit()

        return {
            "success": True,
            "message": "Blood unit added successfully.",
            "unit_id": unit_id
        }

    except ValueError as e:
        return {
            "success": False,
            "message": str(e)
        }

    except sqlite3.IntegrityError as e:
        if conn:
            conn.rollback()

        message = str(e)

        if "barcode" in message.lower() or "unique" in message.lower():
            message = "Barcode already exists."

        return {
            "success": False,
            "message": message
        }

    except sqlite3.Error as e:
        if conn:
            conn.rollback()

        return {
            "success": False,
            "message": f"Database error: {e}"
        }

    finally:
        if conn:
            conn.close()


# ==========================================
# 2. Get All Blood Units
# ==========================================

def get_all_units():
    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            ORDER BY id
        """)

        rows = cursor.fetchall()

        columns = [description[0] for description in cursor.description]

        return [
            dict(zip(columns, row))
            for row in rows
        ]

    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []

    finally:
        if conn:
            conn.close()


# ==========================================
# 3. Get Blood Units By Type
# ==========================================

def get_units_by_type(blood_type):
    conn = None

    try:
        validate_blood_type(blood_type)

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Blood_Units
            WHERE blood_type = ?
            ORDER BY id
        """, (blood_type,))

        rows = cursor.fetchall()

        columns = [description[0] for description in cursor.description]

        return [
            dict(zip(columns, row))
            for row in rows
        ]

    except ValueError:
        raise

    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []

    finally:
        if conn:
            conn.close()


# ==========================================
# 4. Update Blood Unit
# ==========================================

def update_unit(
    unit_id, donor_id, blood_type, collected, expires, barcode
):
    conn = None

    try:
        validate_id(unit_id, "unit ID")

        validate_blood_unit_data(
            donor_id, blood_type, collected, expires, barcode
        )

        conn = get_connection()
        cursor = conn.cursor()

        # Check whether blood unit exists
        cursor.execute(
            "SELECT id FROM Blood_Units WHERE id = ?",
            (unit_id,)
        )

        if cursor.fetchone() is None:
            return {
                "success": False,
                "message": "Blood unit does not exist."
            }

        # Check whether donor exists
        cursor.execute(
            "SELECT id FROM Donors WHERE id = ?",
            (donor_id,)
        )

        if cursor.fetchone() is None:
            return {
                "success": False,
                "message": "Donor does not exist."
            }

        # Update blood unit
        cursor.execute("""
            UPDATE Blood_Units
            SET donor_id = ?,
                blood_type = ?,
                collected = ?,
                expires = ?,
                barcode = ?
            WHERE id = ?
        """, (
            donor_id,
            blood_type,
            collected,
            expires,
            barcode.strip(),
            unit_id
        ))

        conn.commit()

        return {
            "success": True,
            "message": "Blood unit updated successfully.",
            "unit_id": unit_id
        }

    except ValueError as e:
        return {
            "success": False,
            "message": str(e)
        }

    except sqlite3.IntegrityError as e:
        if conn:
            conn.rollback()

        message = str(e)

        if "barcode" in message.lower() or "unique" in message.lower():
            message = "Barcode already exists."

        return {
            "success": False,
            "message": message
        }

    except sqlite3.Error as e:
        if conn:
            conn.rollback()

        return {
            "success": False,
            "message": f"Database error: {e}"
        }

    finally:
        if conn:
            conn.close()


# ==========================================
# 5. Delete Blood Unit
# ==========================================

def delete_unit(unit_id):
    conn = None

    try:
        validate_id(unit_id, "unit ID")

        conn = get_connection()
        cursor = conn.cursor()

        # Check whether blood unit exists
        cursor.execute(
            "SELECT id FROM Blood_Units WHERE id = ?",
            (unit_id,)
        )

        if cursor.fetchone() is None:
            return {
                "success": False,
                "message": "Blood unit does not exist."
            }

        # Delete blood unit
        cursor.execute(
            "DELETE FROM Blood_Units WHERE id = ?",
            (unit_id,)
        )

        conn.commit()

        return {
            "success": True,
            "message": "Blood unit deleted successfully."
        }

    except ValueError as e:
        return {
            "success": False,
            "message": str(e)
        }

    except sqlite3.IntegrityError as e:
        if conn:
            conn.rollback()

        return {
            "success": False,
            "message": f"Integrity error: {e}"
        }

    except sqlite3.Error as e:
        if conn:
            conn.rollback()

        return {
            "success": False,
            "message": f"Database error: {e}"
        }

    finally:
        if conn:
            conn.close()
