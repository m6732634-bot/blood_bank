
import sqlite3
from datetime import date, datetime

from connection import get_connection


# Allowed blood types
VALID_BLOOD_TYPES = {
    "A+", "A-",
    "B+", "B-",
    "AB+", "AB-",
    "O+", "O-"
}


def validate_donor(name, blood_type, last_donation, phone):
    """
    Validate donor information.
    """

    # Validate name
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Donor name cannot be empty.")

    # Validate phone
    if not isinstance(phone, str) or not phone.strip():
        raise ValueError("Phone number cannot be empty.")

    # Validate blood type
    if blood_type not in VALID_BLOOD_TYPES:
        raise ValueError("Invalid blood type.")

    # Validate last donation date
    if last_donation is not None:
        if not isinstance(last_donation, str):
            raise ValueError("Last donation must be a string or None.")

        try:
            parsed_date = datetime.strptime(
                last_donation, "%Y-%m-%d"
            ).date()

            if parsed_date.isoformat() != last_donation:
                raise ValueError("Invalid date format.")

        except ValueError:
            raise ValueError(
                "Last donation must be a valid YYYY-MM-DD date."
            )


def validate_donor_id(donor_id):
    """
    Validate donor ID.
    """

    if isinstance(donor_id, bool) or not isinstance(donor_id, int):
        raise ValueError("Donor ID must be an integer.")

    if donor_id <= 0:
        raise ValueError("Donor ID must be greater than zero.")


def add_donor(name, blood_type, last_donation, phone):
    """
    Add a new donor and return the new donor ID.
    """

    conn = None

    try:
        validate_donor(name, blood_type, last_donation, phone)

        conn = get_connection()

        cursor = conn.execute("""
            INSERT INTO Donors (
                name,
                blood_type,
                last_donation,
                phone
            )
            VALUES (?, ?, ?, ?)
        """, (
            name.strip(),
            blood_type,
            last_donation,
            phone.strip()
        ))

        donor_id = cursor.lastrowid
        conn.commit()

        return {
            "success": True,
            "message": "Donor added successfully.",
            "donor_id": donor_id
        }

    except ValueError as error:
        return {
            "success": False,
            "message": str(error)
        }

    except sqlite3.IntegrityError:
        if conn is not None:
            conn.rollback()

        return {
            "success": False,
            "message": "Phone number already exists."
        }

    except sqlite3.Error as error:
        if conn is not None:
            conn.rollback()

        return {
            "success": False,
            "message": f"Database error: {error}"
        }

    finally:
        if conn is not None:
            conn.close()


def get_donor(donor_id):
    """
    Retrieve one donor by ID.
    Return None if the donor does not exist.
    """

    conn = None

    try:
        validate_donor_id(donor_id)

        conn = get_connection()

        donor = conn.execute("""
            SELECT *
            FROM Donors
            WHERE id = ?
        """, (donor_id,)).fetchone()

        if donor is None:
            return None

        return dict(donor)

    except ValueError as error:
        raise ValueError(str(error)) from error

    except sqlite3.Error as error:
        raise RuntimeError(
            f"Database error: {error}"
        ) from error

    finally:
        if conn is not None:
            conn.close()


def get_all_donors():
    """
    Retrieve all donors.
    Return an empty list if no donors exist.
    """

    conn = None

    try:
        conn = get_connection()

        donors = conn.execute("""
            SELECT *
            FROM Donors
            ORDER BY id
        """).fetchall()

        return [dict(donor) for donor in donors]

    except sqlite3.Error as error:
        raise RuntimeError(
            f"Database error: {error}"
        ) from error

    finally:
        if conn is not None:
            conn.close()


def update_donor(
    donor_id,
    name,
    blood_type,
    last_donation,
    phone
):
    """
    Update an existing donor.
    """

    conn = None

    try:
        validate_donor_id(donor_id)

        validate_donor(
            name,
            blood_type,
            last_donation,
            phone
        )

        conn = get_connection()

        cursor = conn.execute("""
            UPDATE Donors

            SET
                name = ?,
                blood_type = ?,
                last_donation = ?,
                phone = ?

            WHERE id = ?
        """, (
            name.strip(),
            blood_type,
            last_donation,
            phone.strip(),
            donor_id
        ))

        if cursor.rowcount == 0:
            conn.rollback()

            return {
                "success": False,
                "message": "Donor not found."
            }

        conn.commit()

        return {
            "success": True,
            "message": "Donor updated successfully."
        }

    except ValueError as error:
        return {
            "success": False,
            "message": str(error)
        }

    except sqlite3.IntegrityError:
        if conn is not None:
            conn.rollback()

        return {
            "success": False,
            "message": "Phone number already belongs to another donor."
        }

    except sqlite3.Error as error:
        if conn is not None:
            conn.rollback()

        return {
            "success": False,
            "message": f"Database error: {error}"
        }

    finally:
        if conn is not None:
            conn.close()


def delete_donor(donor_id):
    """
    Delete a donor by ID.
    Prevent deletion if the donor has existing blood units.
    """

    conn = None

    try:
        validate_donor_id(donor_id)

        conn = get_connection()

        cursor = conn.execute("""
            DELETE FROM Donors
            WHERE id = ?
        """, (donor_id,))

        if cursor.rowcount == 0:
            conn.rollback()

            return {
                "success": False,
                "message": "Donor not found."
            }

        conn.commit()

        return {
            "success": True,
            "message": "Donor deleted successfully."
        }

    except ValueError as error:
        return {
            "success": False,
            "message": str(error)
        }

    except sqlite3.IntegrityError:
        if conn is not None:
            conn.rollback()

        return {
            "success": False,
            "message": (
                "Cannot delete this donor because "
                "existing blood units are linked to this donor."
            )
        }

    except sqlite3.Error as error:
        if conn is not None:
            conn.rollback()

        return {
            "success": False,
            "message": f"Database error: {error}"
        }

    finally:
        if conn is not None:
            conn.close()
