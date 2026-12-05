import re

def check_license_format(license_no):

    if not re.fullmatch(r"[0-9]{14}", license_no):
        return {
            "status": "invalid_format",
            "message": "Enter a 14-digit FSSAI licence number"
        }

    return {
        "license_number": license_no,
        "format_valid": True,
        "verification_status": "Pending official verification",
        "source": "FSSAI FoSCoS",
        "verification_url": "https://foscos.fssai.gov.in/"
    }