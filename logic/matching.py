
from datetime import datetime, date

from database.blood_unit_db import (
    get_all_units,
    update_unit
)

from database.request_db import (
    get_all_requests,
    update_request_status
)


# ==========================================
# 1. BLOOD COMPATIBILITY
# ==========================================

# Red Blood Cells (RBCs) compatibility
# key(bloodType): value(list of bloodTypes that can receive from it) 

BLOOD_COMPATIBILITY = {
    "O-": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"], 
    "O+": ["O+", "A+", "B+", "AB+"],
    "A-": ["A-", "A+", "AB-", "AB+"],
    "A+": ["A+", "AB+"],
    "B-": ["B-", "B+", "AB-", "AB+"],
    "B+": ["B+", "AB+"],
    "AB-": ["AB-", "AB+"],
    "AB+": ["AB+"]
}


def check_blood_compatibility(donor_type, recipient_type):
    """
    Check if donor blood is compatible with recipient blood.

    Returns:
        True  -> Compatible
        False -> Not compatible
    """

    donor_type = donor_type.strip().upper()
    recipient_type = recipient_type.strip().upper()

    if donor_type not in BLOOD_COMPATIBILITY:
        return False

    if recipient_type not in BLOOD_COMPATIBILITY:
        return False

    return recipient_type in BLOOD_COMPATIBILITY[donor_type]


# ==========================================
# 2. DATE AND EXPIRATION CHECK
# ==========================================

def parse_date(date_value):
    """Convert database date into Python date."""

    if isinstance(date_value, datetime):
        return date_value.date()

    if isinstance(date_value, date):
        return date_value

    return date.fromisoformat(str(date_value)[:10])


def is_unit_valid(unit, today=None):
    """
    Check if a blood unit is available
    and has not expired.
    """

    if today is None:
        today = date.today()

    if unit["status"] != "Available":
        return False

    expiration_date = parse_date(unit["expires"])

    return expiration_date >= today


# ==========================================
# 3. FIND MATCHING BLOOD UNITS
# ==========================================

def find_matching_units(recipient_type, required_units=None):
    """
    Find compatible and non-expired blood units.

    FIFO:
    Oldest collected units come first.

    Args:r
        recipient_type: Patient blood type
        required_units: Number of requested units

    Returns:
        List of matching blood units
    """

    all_units = get_all_units()

    matching_units = []

    for unit in all_units:

        donor_type = unit["blood_type"]

        if not is_unit_valid(unit):
            continue

        if check_blood_compatibility(
            donor_type,
            recipient_type
        ):
            matching_units.append(unit)

    # FIFO: Sort by collection date
    matching_units.sort(
        key=lambda unit: parse_date(unit["collected"])
    )

    if required_units is not None:
        matching_units = matching_units[:required_units]

    return matching_units


# ==========================================
# 4. ISSUE OLDEST BLOOD UNITS
# ==========================================

def issue_oldest_unit(recipient_type, required_units):
    """
    Issue the oldest compatible blood units.

    Returns:
        Dictionary containing:
        - success
        - issued_units
        - issued_count
        - message
    """

    if required_units <= 0:
        return {
            "success": False,
            "issued_units": [],
            "issued_count": 0,
            "message": "Invalid number of units."
        }

    matching_units = find_matching_units(recipient_type)

    selected_units = matching_units[:required_units]

    issued_units = []

    try:
        for unit in selected_units:

            update_unit(
                unit["id"],
                "Issued"
            )

            issued_units.append(unit)

    except Exception as error:
        return {
            "success": False,
            "issued_units": issued_units,
            "issued_count": len(issued_units),
            "message": f"Error issuing units: {error}"
        }

    if len(issued_units) == required_units:
        success = True
        message = "All requested units issued successfully."

    elif len(issued_units) > 0:
        success = False
        message = "Partially fulfilled. Not enough units available."

    else:
        success = False
        message = "No compatible blood units available."

    return {
        "success": success,
        "issued_units": issued_units,
        "issued_count": len(issued_units),
        "message": message
    }


# ==========================================
# 5. PROCESS BLOOD REQUEST
# ==========================================

def process_request(request_id):
    """
    Process a hospital blood request.

    Steps:
    1. Find the request.
    2. Check its status.
    3. Find compatible blood.
    4. Apply FIFO.
    5. Issue available units.
    6. Update request status.
    """

    all_requests = get_all_requests()

    request = None

    for item in all_requests:
        if item["id"] == request_id:
            request = item
            break

    if request is None:
        return {
            "success": False,
            "message": "Request not found."
        }

    if request["status"] == "Fulfilled":
        return {
            "success": False,
            "message": "Request has already been fulfilled."
        }

    result = issue_oldest_unit(
        request["blood_type"],
        int(request["units"])
    )

    issued_count = result["issued_count"]

    if issued_count == int(request["units"]):
        new_status = "Fulfilled"

    elif issued_count > 0:
        new_status = "Partially Fulfilled"

    else:
        new_status = "Pending"

    update_request_status(
        request_id,
        new_status
    )

    result["request_status"] = new_status

    return result


# ==========================================
# 6. PROCESS URGENT REQUEST
# ==========================================

def process_urgent_request(request_id):
    """
    Process an urgent hospital request.
    """

    all_requests = get_all_requests()

    request = None

    for item in all_requests:
        if item["id"] == request_id:
            request = item
            break

    if request is None:
        return {
            "success": False,
            "message": "Request not found."
        }

    if not request["urgent"]:
        return {
            "success": False,
            "message": "This is not an urgent request."
        }

    return process_request(request_id)


# ==========================================
# 7. PROCESS NORMAL REQUEST
# ==========================================

def process_normal_request(request_id):
    """
    Process a normal hospital request.
    """

    all_requests = get_all_requests()

    request = None

    for item in all_requests:
        if item["id"] == request_id:
            request = item
            break

    if request is None:
        return {
            "success": False,
            "message": "Request not found."
        }

    if request["urgent"]:
        return {
            "success": False,
            "message": "This is an urgent request."
        }

    return process_request(request_id)
