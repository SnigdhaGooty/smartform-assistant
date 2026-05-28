import fitz
import os

def fill_pdf(pdf_path, form_data, session_id, form_name):
    os.makedirs("outputs", exist_ok=True)
    output_path = f"outputs/{session_id}_{form_name.replace(' ', '_')}_filled.pdf"

    doc = fitz.open(pdf_path)

    # (page_index, x, y) for each field
    field_coordinates = {
        "full_name":        (0, 300, 182),
        "date_of_birth":    (0, 300, 214),
        "gender":           (0, 300, 246),
        "father_name":      (0, 300, 278),
        "aadhaar_number":   (0, 300, 310),
        "mobile_number":    (0, 300, 342),
        "email":            (0, 300, 374),
        "house_no":         (0, 300, 447),
        "street":           (0, 300, 479),
        "village":          (0, 300, 511),
        "district":         (0, 300, 543),
        "state":            (0, 300, 575),
        "pin_code":         (0, 300, 607),
        "family_members":   (0, 300, 680),
        "annual_income":    (0, 300, 712),
        "caste_category":   (0, 300, 744),
        "bpl_apl":          (1, 300, 72),
    }

    for field_id, value in form_data.items():
        if field_id in field_coordinates:
            page_idx, x, y = field_coordinates[field_id]
            doc[page_idx].insert_text(
                fitz.Point(x, y),
                str(value),
                fontsize=10,
                color=(0.1, 0.1, 0.8),
                fontname="helv"
            )

    doc.save(output_path)
    doc.close()
    return output_path