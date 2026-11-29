#R4 (Donor Eligibility):
def check_donor_eligibility(age, weight):
    
    if age < 18 or age > 65:
        return {
            "eligible": False,
            "message": "Age must be between 18 and 65"
            #dictionary (key:value)
        }

    if weight < 50:
        return {
            "eligible": False,
            "message": "Weight must be at least 50 kg"
        }

    return {
        "eligible": True,
        "message": "Donor is eligible"
    }
#(End of R4)

#R1 (Donation interval):
from datetime import datetime, timedelta

def check_donation_interval(last_donation):

    if not last_donation:
        return {
            "eligible": True,
            "message": "No previous donation"
        }

    try:
        last_date = datetime.strptime(
            last_donation, "%Y-%m-%d"
        ).date()

    except ValueError:
        return {
            "eligible": False,
            "message": "Invalid donation date"
        }

    today = datetime.today().date()

    if last_date > today:
        return {
            "eligible": False,
            "message": "Donation date cannot be in the future"
        }

    if today - last_date < timedelta(days=90):
        return {
            "eligible": False,
            "message": "At least 90 days must pass between donations"
        }

    return {
        "eligible": True,
        "message": "Donation interval is valid"
    }
#(End of R1)

