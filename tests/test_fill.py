# test_fill.py
from pathlib import Path

from forms.pdf_filler import fill_pdf
from tests import ROOT

test_data = {
    "full_name": "Snigdha Gooty",
    "date_of_birth": "01/01/2004",
    "gender": "Female",
    "father_name": "Sreedhar Gooty",
    "aadhaar_number": "123456789012",
    "mobile_number": "9876543210",
    "email": "snigdha@gmail.com",
    "house_no": "12-A",
    "street": "MG Road",
    "village": "Anantapur",
    "district": "Anantapur",
    "state": "Andhra Pradesh",
    "pin_code": "515001",
    "family_members": "4",
    "annual_income": "180000",
    "caste_category": "OBC",
    "bpl_apl": "APL",
}

blank_pdf = ROOT / "forms" / "blank" / "ration_card.pdf"
path = fill_pdf(str(blank_pdf), test_data, "test_001", "Ration_Card")
print(f"Filled PDF saved to: {path}")
