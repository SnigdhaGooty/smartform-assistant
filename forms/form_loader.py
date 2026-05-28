import json
import os

def load_templates():
    with open("forms/templates.json", "r", encoding="utf-8") as f:
        return json.load(f)

def get_all_forms():
    templates = load_templates()
    return {
        form_id: {
            "form_name": data["form_name"],
            "description": data["description"]
        }
        for form_id, data in templates.items()
    }

def get_form_template(form_id):
    templates = load_templates()
    data = templates.get(form_id)
    if not data:
        return None
    return {
        "form_name": data["form_name"],
        "pdf_path": data["pdf_path"],
        "fields": data["fields"]
    }