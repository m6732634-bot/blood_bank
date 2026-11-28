
import sqlite3

try:
    from .connection import get_connection
except ImportError:
    from connection import get_connection


VALID_BLOOD_TYPES = {
    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-"
}

VALID_STATUSES = {
    "Pending",
    "Approved",
    "Completed",
    "Rejected",
    "Cancelled"
}


def add_request(hospital, blood_type, units, urgent):
    """Add a new blood request."""

    if not isinstance(hospital, str) or not hospital.strip():
        return {
            "success": False,
            "message": "Hospital name is required."
        }

    if not isinstance(blood_type, str):
        return {
            "success": False,
            "message": "Invalid blood type."
        }

    blood_type = blood_type.strip().upper()

    if blood_type not in VALID_BLOOD_TYPES:
        return {
            "success": False,
            "message": "Invalid blood type."
        }

    if isinstance(units, bool) or not isinstance(units, int) or units <= 0:
        return {
            "success": False,
            "message": "Units must be a positive integer."
        }

    if not (
        isinstance(urgent, bool)
        or (type(urgent) is int and urgent in (0, 1))
    ):
        return {
            "success": False,
            "message": "Urgent must be True, False, 0, or 1."
        }

    urgent = int(urgent)

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO Requests
            (hospital, blood_type, units, status, urgent)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                hospital.strip(),
                blood_type,
                units,
                "Pending",
                urgent
            )
        )

        conn.commit()

        return {
            "success": True,
            "message": "Request added successfully.",
            "request_id": cursor.lastrowid
        }

    except sqlite3.IntegrityError as e:
        return {
            "success": False,
            "message": f"Database integrity error: {e}"
        }

    except sqlite3.Error as e:
        return {
            "success": False,
            "message": f"Database error: {e}"
        }

    finally:
        if conn is not None:
            conn.close()


def get_all_requests():
    """Retrieve all blood requests."""

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM Requests ORDER BY id"
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []

    finally:
        if conn is not None:
            conn.close()


def update_request_status(request_id, new_status):
    """Update the status of an existing request."""

    if isinstance(request_id, bool) or not isinstance(request_id, int) or request_id <= 0:
        return {
            "success": False,
            "message": "Invalid request ID."
        }

    if not isinstance(new_status, str):
        return {
            "success": False,
            "message": "Invalid request status."
        }

    new_status = new_status.strip().title()

    if new_status not in VALID_STATUSES:
        return {
            "success": False,
            "message": "Invalid request status."
        }

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE Requests
            SET status = ?
            WHERE id = ?
            """,
            (new_status, request_id)
        )

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "Request not found."
            }

        conn.commit()

        return {
            "success": True,
            "message": "Request status updated successfully.",
            "request_id": request_id,
            "new_status": new_status
        }

    except sqlite3.IntegrityError as e:
        return {
            "success": False,
            "message": f"Database integrity error: {e}"
        }

    except sqlite3.Error as e:
        return {
            "success": False,
            "message": f"Database error: {e}"
        }

    finally:
        if conn is not None:
            conn.close()
