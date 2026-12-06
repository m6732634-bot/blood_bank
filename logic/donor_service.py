
from datetime import date, timedelta
from uuid import uuid4

# Database functions
from database.donor_db import (
    add_donor,
    get_donor,
    get_all_donors,
    update_donor,
    delete_donor
)

from database.blood_unit_db import add_blood_unit

# Eligibility functions
from logic.eligibility import (
    check_donor_eligibility,
    check_donation_interval
)


#*******************************
# 1. REGISTER NEW DONOR
#*******************************

def register_donor(donor_data): #Dictionary

    required_fields = [
        "name",
        "age",
        "weight",
        "blood_type",
        "phone"
    ]

    for field in required_fields:
        if field not in donor_data or donor_data[field] in (None, ""):
            return {
                "success": False,
                "message": f"Missing required field: {field}"
            }

    try:
        age = int(donor_data["age"])
        weight = float(donor_data["weight"])

        if age <= 0 or weight <= 0:
            return {
                "success": False,
                "message": "Age and weight must be positive"
            }

        # Check donor eligibility
        eligibility = check_donor_eligibility(age, weight)

        if not eligibility["eligible"]:
            return {
                "success": False,
                "message": eligibility["message"]
            }

        result = add_donor(donor_data) #function from database

        return {
            "success": True,
            "message": "Donor registered successfully",
            "data": result
        }

    except (ValueError, TypeError) as e:
        return {
            "success": False,
            "message": f"Invalid donor data: {e}"
        }

    except Exception as e:
        return {
            "success": False,
            "message": f"Registration failed: {e}"
        }


#*******************************
# 2. GET DONOR
#*******************************

def fetch_donor(donor_id):

    try:
        donor = get_donor(donor_id)

        if donor is None:
            return {
                "success": False,
                "message": "Donor not found"
            }

        return {
            "success": True,
            "message": "Donor found",
            "data": donor
        }

    except Exception as e: #For unexpected errors 
        return {
            "success": False,
            "message": str(e)
        }

#*******************************
# 3. GET ALL DONORS
#*******************************

def fetch_all_donors():

    try:
        donors = get_all_donors() #function from database

        return {
            "success": True,
            "data": donors
        }

    except Exception as e: #For unexpected errors 
        return {
            "success": False,
            "message": str(e),
            "data": []
        }


#*******************************
# 4. UPDATE DONOR
#*******************************

def edit_donor(donor_id, updated_data):

    try:
        donor = get_donor(donor_id)

        if donor is None:
            return {
                "success": False,
                "message": "Donor not found"
            }

        result = update_donor(donor_id, updated_data) #function from database

        return {
            "success": True,
            "message": "Donor updated successfully",
            "data": result
        }

    except Exception as e: #For unexpected errors
        return {
            "success": False,
            "message": str(e)
        }


#*******************************
# 5. DELETE DONOR
#*******************************

def remove_donor(donor_id):

    try:
        donor = get_donor(donor_id)

        if donor is None:
            return {
                "success": False,
                "message": "Donor not found"
            }

        delete_donor(donor_id) #function from database

        return {
            "success": True,
            "message": "Donor deleted successfully"
        }

    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }


#*******************************
# 6. RECORD DONATION
#*******************************

def record_donation(donor_id, donation_date=None):

    try:
        # Get donor
        donor = get_donor(donor_id)

        if donor is None:
            return {
                "success": False,
                "message": "Donor not found"
            }

        # Check age and weight eligibility
        eligibility = check_donor_eligibility(
            int(donor["age"]),
            float(donor["weight"])
        )

        if not eligibility["eligible"]:
            return {
                "success": False,
                "message": eligibility["message"]
            }

        # Check 90-day donation interval
        interval = check_donation_interval(
            donor["last_donation"]
        )

        if not interval["eligible"]:
            return {
                "success": False,
                "message": interval["message"]
            }

        # Set donation date
        if donation_date is None:
            donation_date = date.today()

        elif isinstance(donation_date, str):
            donation_date = date.fromisoformat(donation_date)

        if donation_date > date.today():
            return {
                "success": False,
                "message": "Donation date cannot be in the future"
            }

        # Generate unique barcode
        barcode = str(uuid4())

        # Calculate expiration date (35 days)
        expiration_date = donation_date + timedelta(days=35)

        # Create blood unit
        blood_unit = {
            "donor_id": donor_id,
            "blood_type": donor["blood_type"],
            "collection_date": donation_date.isoformat(),
            "expiration_date": expiration_date.isoformat(),
            "barcode": barcode,
            "status": "Available"
        }

        # Save blood unit
        add_blood_unit(blood_unit)

        # Update donor's last donation date
        update_donor(
            donor_id,
            {"last_donation": donation_date.isoformat()}
        )

        return {
            "success": True,
            "message": "Donation recorded successfully",
            "barcode": barcode,
            "expiration_date": expiration_date.isoformat()
        }

    except Exception as e:
        return {
            "success": False,
            "message": f"Donation failed: {e}"
        }
