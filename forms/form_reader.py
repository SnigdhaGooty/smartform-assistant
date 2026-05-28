import fitz  # pymupdf

def extract_fields_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    fields = []

    for page in doc:
        for widget in page.widgets():
            field = {
                "id": widget.field_name,
                "label": widget.field_name.replace("_", " ").replace("-", " ").title(),
                "type": widget.field_type_string,  # Text, CheckBox, RadioButton etc.
                "page": page.number,
                "rect": list(widget.rect),  # position on page
                "question": f"Please provide your {widget.field_name.replace('_', ' ').replace('-', ' ').lower()}."
            }
            fields.append(field)

    doc.close()
    return fields