import fitz
import os

forms = {
    "forms/blank/ration_card.pdf": [
        "Full Name", "Date of Birth", "Gender", "Father",
        "Aadhaar Number", "Mobile Number", "Email Address",
        "House No", "Street", "Village", "District", "State",
        "PIN Code", "Number of Family", "Annual Family",
        "Caste Category", "BPL"
    ],
    "forms/blank/domicile_certificate.pdf": [
        "Full Name", "Date of Birth", "Gender", "Father",
        "Mother", "Aadhaar Number", "Mobile Number", "Nationality",
        "House No", "Street", "Village", "Taluk", "District",
        "State", "PIN Code", "Years of Residence", "Purpose", "Proof"
    ],
    "forms/blank/caste_certificate.pdf": [
        "Full Name", "Date of Birth", "Gender", "Father",
        "Mother", "Aadhaar Number", "Mobile Number", "Religion",
        "Caste", "Sub-Caste", "Category", "State of Origin",
        "Proof Document", "Document Number",
        "House No", "Street", "Village", "District", "State", "PIN Code"
    ],
    "forms/blank/driving_licence.pdf": [
        "Full Name", "Date of Birth", "Gender", "Father",
        "Aadhaar Number", "Mobile Number", "Email", "Blood Group",
        "Nationality", "House No", "Street", "Village",
        "District", "State", "PIN Code",
        "Licence Type", "Vehicle Class", "Learner Licence No",
        "Learner Licence Date", "RTO", "Education",
        "Holding Existing", "Existing DL"
    ],
    "forms/blank/passport_application.pdf": [
        "Given Name", "Surname", "Date of Birth", "Place of Birth",
        "Gender", "Marital Status", "Father", "Mother", "Spouse",
        "Aadhaar", "PAN", "Mobile", "Email",
        "House No", "Street", "Village", "District", "State",
        "PIN Code", "Police Station",
        "Passport Type", "Booklet", "Scheme",
        "Previously held", "Previous Passport", "Date of Issue",
        "Place of Issue", "Emergency Contact Name", "Emergency Contact Mobile"
    ],
    "forms/blank/scholarship_application.pdf": [
        "Full Name", "Date of Birth", "Gender", "Father",
        "Mother", "Aadhaar Number", "Mobile Number", "Email",
        "Caste", "Religion",
        "Current Course", "Institution Name", "Institution Address",
        "Board", "Admission Year", "Previous Exam", "Previous Class",
        "Roll Number",
        "Annual Family", "Income Certificate", "Bank Name",
        "Branch", "Account Number", "IFSC", "Scholarship Type"
    ],
}

for pdf_path, fields in forms.items():
    if not os.path.exists(pdf_path):
        print(f"SKIP (not found): {pdf_path}")
        continue
    print(f"\n=== {pdf_path} ===")
    doc = fitz.open(pdf_path)
    for i, page in enumerate(doc):
        for field in fields:
            results = page.search_for(field)
            if results:
                rect = results[0]
                print(f"  Page {i+1} | {field}: x={rect.x1:.0f}, y={rect.y0:.0f}")
    doc.close()