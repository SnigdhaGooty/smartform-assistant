import json
import os
import re
from datetime import date, datetime
from dotenv import load_dotenv

from agent.prompts import (
    conversation_prompt,
    extraction_prompt,
    validation_prompt,
    transliteration_prompt,
)
from agent.memory import create_memory
from forms.form_loader import get_form_template
from langchain_openai import ChatOpenAI


load_dotenv()

llm = ChatOpenAI(
    api_key=os.getenv("SARVAM_API_KEY"),
    base_url="https://api.sarvam.ai/v1",
    model="sarvam-m",
    temperature=0,
    max_tokens=300
)

class SmartFormAgent:
    def __init__(self, form_id, selected_language="English"):
        self.memory = create_memory()
        self.form_state = {}
        self.current_field_index = 0
        self.template = get_form_template(form_id)
        self.fields = self.template["fields"]
        self.form_name = self.template["form_name"]
        self.last_error = None
        self.field_moved = False
        self.conversation_language = selected_language or "English"
        self.language_set_by_user = bool(selected_language)

    @property
    def current_field(self):
        if self.current_field_index < len(self.fields):
            return self.fields[self.current_field_index]
        return None

    def is_complete(self):
        return self.current_field_index >= len(self.fields)

    def _detect_language(self, text):
        text = text.strip()
        words = text.split()

        if len(words) < 3:
            return None

        hindi_chars = sum(1 for c in text if '\u0900' <= c <= '\u097F')
        gurmukhi_chars = sum(1 for c in text if '\u0A00' <= c <= '\u0A7F')
        telugu_chars = sum(1 for c in text if '\u0C00' <= c <= '\u0C7F')
        kannada_chars = sum(1 for c in text if '\u0C80' <= c <= '\u0CFF')
        tamil_chars = sum(1 for c in text if '\u0B80' <= c <= '\u0BFF')
        malayalam_chars = sum(1 for c in text if '\u0D00' <= c <= '\u0D7F')

        total_chars = len(text.replace(" ", ""))
        if total_chars == 0:
            return None

        threshold = 0.3

        if hindi_chars / total_chars > threshold:
            return "Hindi"
        if gurmukhi_chars / total_chars > threshold:
            return "Punjabi"
        if telugu_chars / total_chars > threshold:
            return "Telugu"
        if kannada_chars / total_chars > threshold:
            return "Kannada"
        if tamil_chars / total_chars > threshold:
            return "Tamil"
        if malayalam_chars / total_chars > threshold:
            return "Malayalam"

        return "English"

    def _contains_indic_script(self, text):
        for c in text:
            if ('\u0900' <= c <= '\u097F' or
                '\u0A00' <= c <= '\u0A7F' or
                '\u0B80' <= c <= '\u0BFF' or
                '\u0C00' <= c <= '\u0C7F' or
                '\u0C80' <= c <= '\u0CFF' or
                '\u0D00' <= c <= '\u0D7F'):
                return True
        return False

    def _normalize_response_text(self, response):
        if response is None:
            return ""
        text = str(response).strip()
        
        # Strip <think>...</think> tags (Sarvam AI reasoning blocks)
        if "<think>" in text:
            think_start = text.find("<think>")
            think_end = text.find("</think>")
            if think_start != -1 and think_end != -1:
                # Remove the think block and keep everything after it
                text = text[think_end + 8:].strip()
        
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return text.strip()

    def _parse_json_response(self, text):
        if not text:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            json_start = text.find("{")
            json_end = text.rfind("}")
            if json_start != -1 and json_end != -1 and json_end > json_start:
                try:
                    return json.loads(text[json_start:json_end + 1])
                except json.JSONDecodeError:
                    pass
        return None

    def _strip_filler_phrases(self, text):
        if not text:
            return text

        cleaned = text.strip()

        leading_patterns = [
            r'^(?:my name is|my names|my name\'s|my name|i am|i\'m|it is|the answer is|this is|the answer was|my|mera naam hai|mera naam|main hoon|main hun|naam hai|naam|ਮੇਰਾ ਨਾਮ ਹੈ|ਮੇਰਾ ਨਾਮ|ਮੈਂ ਹਾਂ|main haan|ਨਾ పేరు|నా పేరు|నేను|ನನ್ನ ಹೆಸರು|ನಾನು|എന്റെ പേര്|ഞാൻ|ഞാന്)\s+',
            r'^[A-Za-z]?name is\s+',
            r'^[A-Za-z]?naam\s+',
        ]
        trailing_patterns = [
            r'\s+(?:hai|hoon|hun|he|है|हूँ|हूं|ਹੈ|ਹਾਂ|haan|ani|andi|అని|అండి|agi|ide|ಆಗಿ|ಇದೆ|ആണ്|ഉണ്ട്|ആണ്‌)\s*$',
            r'\s+(?:is|am|are)\s*$',
        ]

        for pattern in leading_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        for pattern in trailing_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)

        return cleaned.strip()

    def _transliterate_to_english(self, value, field):
        if not value or not self._contains_indic_script(value):
            return value

        chain = transliteration_prompt | llm
        response = chain.invoke({
            "field": field["label"],
            "value": value
        })
        text = self._normalize_response_text(response.content)
        parsed = self._parse_json_response(text)
        if parsed and "english_value" in parsed:
            english_value = str(parsed["english_value"]).strip()
            # Guard against dropped initial consonants in person names
            if field and "name" in field.get("id", ""):
                english_value = self._fix_name_initial_drop(value, english_value)
            return english_value
        if text and not self._contains_indic_script(text):
            english_value = text.strip()
            if field and "name" in field.get("id", ""):
                english_value = self._fix_name_initial_drop(value, english_value)
            return english_value
        return value

    def _fix_name_initial_drop(self, original_value, transliterated_value):
        original = str(original_value or "").strip()
        transliterated = str(transliterated_value or "").strip()
        if not original or not transliterated:
            return transliterated_value

        # Common symptom from voice+LLM transliteration: "రోహిత్" -> "Ohit"
        first_char = original[0]
        starts_with_vowel = transliterated[:1].lower() in {"a", "e", "i", "o", "u"}
        if starts_with_vowel:
            initial_map = {
                "ర": "R", "र": "R", "ਰ": "R", "ರ": "R", "ர": "R", "ര": "R",
                "క": "K", "क": "K", "ਕ": "K", "ಕ": "K", "க": "K", "ക": "K",
                "మ": "M", "म": "M", "ਮ": "M", "ಮ": "M", "ம": "M", "മ": "M",
                "న": "N", "न": "N", "ਨ": "N", "ನ": "N", "ந": "N", "ന": "N",
                "స": "S", "स": "S", "ਸ": "S", "ಸ": "S", "ச": "S", "സ": "S",
                "ప": "P", "प": "P", "ਪ": "P", "ಪ": "P", "ப": "P", "പ": "P",
                "త": "T", "त": "T", "ਤ": "T", "ತ": "T", "த": "T", "ത": "T",
                "ల": "L", "ल": "L", "ਲ": "L", "ಲ": "L", "ல": "L", "ല": "L",
                "బ": "B", "ब": "B", "ਬ": "B", "ಬ": "B", "ப": "B", "ബ": "B",
                "వ": "V", "व": "V", "ਵ": "V", "ವ": "V", "வ": "V", "വ": "V",
                "గ": "G", "ग": "G", "ਗ": "G", "ಗ": "G", "க": "G", "ഗ": "G",
                "హ": "H", "ह": "H", "ਹ": "H", "ಹ": "H", "ஹ": "H", "ഹ": "H",
                "య": "Y", "य": "Y", "ਯ": "Y", "ಯ": "Y", "ய": "Y", "യ": "Y",
                "జ": "J", "ज": "J", "ਜ": "J", "ಜ": "J", "ஜ": "J", "ജ": "J",
                "ద": "D", "द": "D", "ਦ": "D", "ದ": "D", "த": "D", "ദ": "D",
            }
            prefix = initial_map.get(first_char)
            if prefix and not transliterated.lower().startswith(prefix.lower()):
                return f"{prefix}{transliterated[0].lower()}{transliterated[1:]}"
        return transliterated

    def extract_field_value(self, user_input, field):
        chain = extraction_prompt | llm
        response = chain.invoke({
            "field": field["label"],
            "response": user_input
        })
        text = self._normalize_response_text(response.content)
        parsed = self._parse_json_response(text)
        if parsed and "extracted_value" in parsed:
            return parsed
        if text and not self._contains_indic_script(text):
            return {
                "extracted_value": text,
                "is_valid": True,
                "clarification_needed": False
            }
        return {
            "extracted_value": user_input,
            "is_valid": True,
            "clarification_needed": False
        }

    def validate_field_value(self, field_id, value):
        chain = validation_prompt | llm
        response = chain.invoke({
            "field": field_id,
            "value": value
        })
        text = self._normalize_response_text(response.content)
        parsed = self._parse_json_response(text)
        if parsed and "is_valid" in parsed:
            if parsed.get("cleaned_value"):
                return parsed
            if parsed.get("is_valid") and text and not self._contains_indic_script(text):
                parsed["cleaned_value"] = text
                return parsed
        return {
            "is_valid": True,
            "cleaned_value": value,
            "error_message": ""
        }

    def _allows_na(self, field):
        question = (field or {}).get("question", "")
        return "say na" in question.lower()

    def _is_na(self, value):
        return str(value or "").strip().lower() in {"na", "n/a", "not applicable", "none"}

    def _parse_date_value(self, value):
        raw = str(value or "").strip()
        if not raw:
            return None

        normalized = (
            raw.replace(".", "/")
            .replace("-", "/")
            .replace("\\", "/")
            .replace(",", " ")
        )
        normalized = re.sub(r"\s+", " ", normalized).strip()
        normalized = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", normalized, flags=re.IGNORECASE)

        formats = [
            "%d/%m/%Y",
            "%d/%m/%y",
            "%Y/%m/%d",
            "%d %B %Y",
            "%d %b %Y",
            "%B %d %Y",
            "%b %d %Y",
        ]
        for fmt in formats:
            try:
                parsed = datetime.strptime(normalized, fmt).date()
                return parsed
            except ValueError:
                continue
        return None

    def _looks_like_gibberish(self, text):
        compact = re.sub(r"\s+", "", str(text or "").lower())
        if not compact:
            return True
        if re.fullmatch(r"([a-z0-9])\1{2,}", compact):
            return True
        junk_tokens = {
            "xxx", "xxxx", "xxxxx", "asdf", "asdfg", "qwer", "qwerty",
            "test", "dummy", "name", "abc", "abcd", "zzzz", "0000"
        }
        return compact in junk_tokens

    def _parse_indian_amount(self, value):
        text = str(value or "").strip().lower().replace(",", "")
        if not text:
            return None

        # Handle simple numeric values directly
        numeric_match = re.search(r"\d+(\.\d+)?", text)
        if not numeric_match:
            return None
        number = float(numeric_match.group(0))

        if "crore" in text or "cr" in text:
            number *= 10000000
        elif "lakh" in text or "lac" in text:
            number *= 100000
        elif "k" in text and "bank" not in text:
            number *= 1000

        return int(round(number))

    def _extract_integer_from_text(self, value):
        text = str(value or "").strip().lower()
        digits = re.sub(r"\D", "", text)
        if digits:
            return int(digits)

        word_to_num = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
            "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
            "nineteen": 19, "twenty": 20,
        }
        return word_to_num.get(text)

    def _rule_error(self, wrong, expected, example):
        return f"{wrong} {expected} For example: {example}."

    def _strict_validate_field(self, field, value):
        field_id = field["id"]
        cleaned = str(value or "").strip()
        cleaned_lower = cleaned.lower()
        na_allowed = self._allows_na(field)

        if not cleaned:
            return {
                "is_valid": False,
                "cleaned_value": "",
                "error_message": self._rule_error(
                    "The input is empty.",
                    "Please enter a value in the required format.",
                    "Ramu Prasad",
                ),
            }

        if na_allowed and self._is_na(cleaned):
            return {"is_valid": True, "cleaned_value": "NA", "error_message": ""}

        if field_id == "date_of_birth" or "date" in field_id:
            parsed_date = self._parse_date_value(cleaned)
            if parsed_date is None:
                return {
                    "is_valid": False,
                    "cleaned_value": cleaned,
                    "error_message": self._rule_error(
                        "That does not look like a valid date.",
                        "Please enter the date in DD/MM/YYYY format.",
                        "15/08/1990",
                    ),
                }
            if field_id == "date_of_birth":
                today = date.today()
                age = today.year - parsed_date.year - (
                    (today.month, today.day) < (parsed_date.month, parsed_date.day)
                )
                if age < 1 or age > 120:
                    return {
                        "is_valid": False,
                        "cleaned_value": cleaned,
                        "error_message": self._rule_error(
                            "The date of birth is outside the allowed age range.",
                            "Age must be between 1 and 120 years.",
                            "15/08/1990",
                        ),
                    }
            return {"is_valid": True, "cleaned_value": parsed_date.strftime("%d/%m/%Y"), "error_message": ""}

        digits_only = re.sub(r"\D", "", cleaned)

        if field_id == "aadhaar_number":
            if len(digits_only) != 12:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Aadhaar number is invalid.", "It must contain exactly 12 digits.", "234567891234")}
            return {"is_valid": True, "cleaned_value": digits_only, "error_message": ""}

        if field_id in {"mobile_number", "emergency_contact_mobile"}:
            if not re.fullmatch(r"[6-9]\d{9}", digits_only):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Mobile number is invalid.", "It must be 10 digits and start with 6, 7, 8, or 9.", "9876543210")}
            return {"is_valid": True, "cleaned_value": digits_only, "error_message": ""}

        if field_id == "pin_code":
            if not re.fullmatch(r"\d{6}", digits_only):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("PIN code is invalid.", "It must contain exactly 6 digits.", "515001")}
            return {"is_valid": True, "cleaned_value": digits_only, "error_message": ""}

        if field_id == "email":
            if self._is_na(cleaned):
                return {"is_valid": True, "cleaned_value": "NA", "error_message": ""}
            email_candidate = cleaned.replace(" ", "")
            if self._contains_indic_script(email_candidate):
                email_candidate = self._transliterate_to_english(
                    email_candidate,
                    {"id": "email", "label": "Email Address"}
                )
            email_candidate = str(email_candidate).replace(" ", "")
            if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email_candidate):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Email address is invalid.", "Please enter a valid email address or type NA.", "name@gmail.com")}
            return {"is_valid": True, "cleaned_value": email_candidate, "error_message": ""}

        if field_id == "ifsc_code":
            if not re.fullmatch(r"[A-Za-z]{4}0[A-Za-z0-9]{6}", cleaned):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("IFSC code is invalid.", "It must be 11 characters: 4 letters, then 0, then 6 alphanumeric characters.", "SBIN0001234")}
            return {"is_valid": True, "cleaned_value": cleaned.upper(), "error_message": ""}

        if field_id == "pan_number":
            if not re.fullmatch(r"[A-Za-z]{5}\d{4}[A-Za-z]", cleaned):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "PAN must be in valid format (e.g. ABCDE1234F)."}
            return {"is_valid": True, "cleaned_value": cleaned.upper(), "error_message": ""}

        if field_id == "gender":
            gender_map = {"male": "Male", "female": "Female", "other": "Other"}
            if cleaned_lower not in gender_map:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Gender value is invalid.", "Please enter Male, Female, or Other.", "Male")}
            return {"is_valid": True, "cleaned_value": gender_map[cleaned_lower], "error_message": ""}

        if field_id == "bpl_apl":
            status_map = {
                "bpl": "BPL",
                "below poverty line": "BPL",
                "apl": "APL",
                "above poverty line": "APL",
            }
            if cleaned_lower not in status_map:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("BPL/APL status is invalid.", "Please enter BPL or APL.", "BPL")}
            return {"is_valid": True, "cleaned_value": status_map[cleaned_lower], "error_message": ""}

        if field_id in {"existing_dl", "prev_passport"}:
            yes_no_map = {"yes": "Yes", "no": "No"}
            if cleaned_lower not in yes_no_map:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Please answer with Yes or No."}
            return {"is_valid": True, "cleaned_value": yes_no_map[cleaned_lower], "error_message": ""}

        if field_id in {"category", "caste_category"}:
            category_map = {"general": "General", "obc": "OBC", "sc": "SC", "st": "ST", "others": "Others", "other": "Others"}
            if field_id == "caste_category":
                category_map.pop("others", None)
                category_map.pop("other", None)
            if cleaned_lower not in category_map:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Please enter a valid category option."}
            return {"is_valid": True, "cleaned_value": category_map[cleaned_lower], "error_message": ""}

        if field_id == "area_type":
            area_map = {"rural": "Rural", "urban": "Urban"}
            if cleaned_lower not in area_map:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Area type is invalid.", "Please enter Rural or Urban.", "Urban")}
            return {"is_valid": True, "cleaned_value": area_map[cleaned_lower], "error_message": ""}

        if field_id in {"family_members", "years_of_residence"}:
            numeric_value = self._extract_integer_from_text(cleaned)
            if numeric_value is None:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("The value is not a valid number.", "Please enter a number.", "4")}
            if numeric_value <= 0:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("The value is out of range.", "It must be greater than 0.", "4")}
            if field_id == "family_members" and (numeric_value < 1 or numeric_value > 20):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Family members count is invalid.", "It must be between 1 and 20.", "4")}
            return {"is_valid": True, "cleaned_value": str(numeric_value), "error_message": ""}

        if field_id == "annual_income":
            amount = self._parse_indian_amount(cleaned)
            if amount is None:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Annual income is invalid.", "Please enter income as a number (amount/lakh/crore accepted).", "2 lakhs")}
            if amount < 0 or amount > 100000000:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Annual income is out of allowed range.", "It must be between 0 and 10 crore.", "180000")}
            return {"is_valid": True, "cleaned_value": str(amount), "error_message": ""}

        if field_id == "account_number":
            if not re.fullmatch(r"\d{9,18}", digits_only):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": self._rule_error("Bank account number is invalid.", "It must be between 9 and 18 digits.", "9876543210")}
            return {"is_valid": True, "cleaned_value": digits_only, "error_message": ""}

        if field_id == "admission_year":
            if not re.fullmatch(r"\d{4}", digits_only):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Admission year must be 4 digits (YYYY)."}
            year = int(digits_only)
            current_year = date.today().year
            if year < 1950 or year > current_year + 1:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Please enter a valid admission year."}
            return {"is_valid": True, "cleaned_value": str(year), "error_message": ""}

        if field_id == "prev_percentage":
            percent_text = cleaned.replace("%", "").strip()
            try:
                percent = float(percent_text)
            except ValueError:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Please enter a valid percentage value."}
            if percent < 0 or percent > 100:
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Percentage must be between 0 and 100."}
            return {"is_valid": True, "cleaned_value": f"{percent:g}%", "error_message": ""}

        name_like_fields = {
            "full_name", "farmer_name", "account_holder", "father_name", "father_husband_name",
            "mother_name", "spouse_name", "given_name", "surname", "father_given_name",
            "father_surname", "mother_given_name", "mother_surname", "emergency_contact_name",
        }
        if field_id in name_like_fields or field_id.endswith("_name"):
            alpha_only = re.sub(r"[^A-Za-z ]", "", cleaned).strip()
            collapsed = re.sub(r"\s+", " ", alpha_only)
            compact = collapsed.replace(" ", "")
            if len(compact) < 3:
                return {
                    "is_valid": False,
                    "cleaned_value": cleaned,
                    "error_message": "Please enter a valid name (at least 3 letters).",
                }
            # Reject obvious junk patterns like "xxx", "aaaa", "asdf", "qwerty", "test"
            if re.fullmatch(r"([A-Za-z])\1{2,}", compact):
                return {
                    "is_valid": False,
                    "cleaned_value": cleaned,
                    "error_message": self._rule_error("That does not look like a valid name.", "Please enter a real name using letters.", "Ramu Prasad"),
                }
            if self._looks_like_gibberish(compact):
                return {
                    "is_valid": False,
                    "cleaned_value": cleaned,
                    "error_message": self._rule_error("That does not look like a valid name.", "Please enter a real name using letters.", "Ramu Prasad"),
                }
            return {"is_valid": True, "cleaned_value": collapsed.title(), "error_message": ""}

        place_like_fields = {
            "district", "state", "village", "street", "house_no", "sub_district", "area",
            "village_town", "city", "place_of_birth", "taluk", "police_station", "rto_office",
            "institution_name", "institution_address", "prev_issue_place", "state_of_origin",
        }
        if field_id in place_like_fields:
            if self._looks_like_gibberish(cleaned):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "That does not look like a valid place/address."}
            if not re.fullmatch(r"[A-Za-z0-9\s\-\/\.,#]+", cleaned):
                return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Please enter a valid place/address using letters and numbers."}
            return {"is_valid": True, "cleaned_value": re.sub(r"\s+", " ", cleaned).strip().title(), "error_message": ""}

        # For generic text fields, keep a simple sanity check against obvious junk
        if not re.search(r"[A-Za-z0-9]", cleaned):
            return {"is_valid": False, "cleaned_value": cleaned, "error_message": "Please provide a meaningful value."}

        return {"is_valid": True, "cleaned_value": cleaned, "error_message": ""}

    def _default_assistant_reply(self, next_field=None):
        """Generate a localized fallback response when model is unavailable."""
        # Always provide a substantive response, not just thanks
        defaults = {
            "English": "Thank you for that answer.",
            "Hindi": "आपके उत्तर के लिए धन्यवाद।",
            "Punjabi": "ਤੁਹਾਡੇ ਜਵਾਬ ਦਾ ਸ਼ੁਕਰੀਆ।",
            "Telugu": "మీ సమాధానానికి ధన్యవాదాలు.",
            "Kannada": "ನಿಮ್ಮ ಉತ್ತರಕ್ಕೆ ಧನ್ಯವಾದ.",
            "Tamil": "உங்கள் பதிलுக்கு நன்றி.",
            "Malayalam": "നിങ്ങളുടെ മറുപടിക്കു നന്ദി.",
        }
        
        base_reply = defaults.get(self.conversation_language, defaults["English"])
        
        # If we have next field, ask it too
        if next_field is not None and "question" in next_field:
            return f"{base_reply} {next_field['question']}"
        
        return base_reply

    def _get_clarification_prompt(self, field):
        """Generate a localized clarification prompt asking user to re-enter."""
        clarification_messages = {
            "English": f"I didn't understand that. Please try again with a valid answer for: {field['question']}",
            "Hindi": f"मुझे वह समझ नहीं आया। कृपया फिर से कोशिश करें: {field['question']}",
            "Punjabi": f"ਮੈਨੂੰ ਇਹ ਸਮਝ ਨਹੀਂ ਆਇਆ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ: {field['question']}",
            "Telugu": f"నాకు అర్థం కాలేదు. దయచేసి మళ్లీ ప్రయత్నించండి: {field['question']}",
            "Kannada": f"ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ: {field['question']}",
            "Tamil": f"நான் புரிந்துகொள்ளவில்லை. தயவு செய்து மீண்டும் முயற்சி செய்யவும்: {field['question']}",
            "Malayalam": f"എനിക്ക് മനസ്സിലായില്ല. ദയവായി വീണ്ടും ശ്രമിക്കുക: {field['question']}",
        }
        return clarification_messages.get(self.conversation_language, clarification_messages["English"])

    # ---- everything below unchanged ----
    

    def chat(self, user_input):
        if self.is_complete():
            return "Form is complete! Your filled form is ready to download.", self.form_state

        # Check if user wants to update a previous field
        update_check = self._check_for_update_request(user_input)
        if update_check:
            return update_check, self.form_state

        self.field_moved = False
        current_field_snapshot = self.current_field

        # Use user-selected language if provided; otherwise detect language on longer sentences
        if not self.language_set_by_user:
            detected = self._detect_language(user_input)
            if detected and len(user_input.strip().split()) >= 3:
                self.conversation_language = detected
                self.language_set_by_user = True

        # Clean the raw input first to remove common filler phrases
        cleaned_input = self._strip_filler_phrases(user_input)

        # Always treat user input as the value — extraction just cleans it up
        extraction = self.extract_field_value(cleaned_input, current_field_snapshot)

        # If extraction completely failed to understand, use raw input anyway
        extracted_value = extraction.get("extracted_value", "").strip()
        if not extracted_value:
            extracted_value = cleaned_input

        extracted_value = self._strip_filler_phrases(extracted_value)
        extracted_value = self._transliterate_to_english(extracted_value, current_field_snapshot)

        # Check if LLM flagged the input as needing clarification (e.g., invalid, unrelated)
        # Treat clarification_needed as a validation failure so the error flow handles it properly
        if extraction.get("clarification_needed", False):
            # Provide localized error message based on user's language
            error_messages = {
                "English": "I didn't understand that response. Please try again.",
                "Hindi": "मुझे वह समझ नहीं आया। कृपया फिर से कोशिश करें।",
                "Punjabi": "ਮੈਨੂੰ ਇਹ ਸਮझ ਨਹੀਂ ਆਇਆ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ।",
                "Telugu": "నాకు అర్థం కాలేదు. దయచేసి మళ్లీ ప్రయత్నించండి.",
                "Kannada": "ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
                "Tamil": "நான் புரிந்துகொள்ளவில்லை. தயவு செய்து மீண்டும் முயற்சி செய்யவும்.",
                "Malayalam": "എനിക്ക് മനസ്സിലായില്ല. ദയവായി വീണ്ടും ശ്രമിക്കുക.",
            }
            self.last_error = error_messages.get(self.conversation_language, error_messages["English"])
            validation = {"is_valid": False, "error_message": self.last_error}
        else:
            # Always run validation
            validation = self.validate_field_value(
                current_field_snapshot["id"],
                extracted_value
            )
            if validation.get("is_valid", False):
                strict_validation = self._strict_validate_field(current_field_snapshot, validation.get("cleaned_value") or extracted_value)
                validation = strict_validation

        if validation["is_valid"]:
            final_value = validation["cleaned_value"] or extracted_value
            final_value = self._strip_filler_phrases(final_value)
            if self._contains_indic_script(final_value):
                final_value = self._transliterate_to_english(final_value, current_field_snapshot)
            self.form_state[current_field_snapshot["id"]] = final_value
            self.current_field_index += 1
            self.last_error = None
            self.field_moved = True

            # Skip over already-filled fields (handles post-update resume)
            while (
                self.current_field_index < len(self.fields) and
                self.fields[self.current_field_index]["id"] in self.form_state
            ):
                self.current_field_index += 1
        else:
            self.last_error = validation["error_message"]

        # Build hard language instruction
        language_instruction = (
            f"IMPORTANT: Always respond in {self.conversation_language} only. "
            f"Do not switch languages regardless of what script the user's answer is in. "
            f"If the user gave a short answer like a name or number in another script, "
            f"that is just their answer — keep responding in {self.conversation_language}. "
            f"Always store all extracted form values in English only, transliterating non-English script input to English when needed."
        )

        # Build instruction for LLM
        if not self.is_complete():
            next_field = self.fields[self.current_field_index]

            if self.last_error:
                instruction = (
                    f"ALWAYS respond in {self.conversation_language} ONLY. "
                    f"The user's answer was invalid. "
                    f"First, explain this validation issue in {self.conversation_language}: '{self.last_error}'. "
                    f"Then on a new line, ask the SAME field question again in {self.conversation_language}. "
                    f"The original question is: '{current_field_snapshot['question']}'. "
                    f"You MUST provide both the error message AND the question. Do not provide an empty response."
                )
            else:
                instruction = (
                    f"ALWAYS respond in {self.conversation_language} ONLY. "
                    f"First, warmly acknowledge the user's answer in ONE sentence. "
                    f"Then, immediately ask the NEXT field question in {self.conversation_language}. "
                    f"The original next question is: '{next_field['question']}'. "
                    f"Respond with BOTH the acknowledgement and the question — never leave either out."
                )
        else:
            instruction = (
                f"All fields for the {self.form_name} are now collected. "
                f"Warmly congratulate the user and tell them their filled form is ready to download. "
                f"Always provide a response — do not say nothing."
            )

        history = self.memory.load_memory_variables()
        chain = conversation_prompt | llm
        
        try:
            response = chain.invoke({
                "user_input": user_input,
                "current_field": instruction,
                "filled_fields": str(self.form_state),
                "history": history,
                "language_hint": language_instruction
            })
        except Exception as e:
            # If LLM call fails, use fallback immediately
            if not self.is_complete():
                response_content = self._default_assistant_reply(next_field)
            else:
                response_content = f"All fields for the {self.form_name} are now collected. Your filled form is ready to download."
            self.memory.save_context(user_input, response_content)
            return response_content, self.form_state

        # Safely extract content from response
        response_text = ""
        if hasattr(response, 'content'):
            response_text = response.content if response.content else ""
        else:
            response_text = str(response) if response else ""
        
        response_content = self._normalize_response_text(response_text)
        
        # If still empty, use fallback
        if not response_content or not response_content.strip():
            if self.last_error:
                # Error case: provide localized error message and re-ask the question
                response_content = (
                    f"{self.last_error}\n\n{current_field_snapshot['question']}"
                )
            elif not self.is_complete():
                response_content = self._default_assistant_reply(next_field)
            else:
                response_content = f"All fields for the {self.form_name} are now collected. Your filled form is ready to download."

        self.memory.save_context(user_input, response_content)
        return response_content, self.form_state

    def _check_for_update_request(self, user_input):
        user_lower = user_input.lower()

        update_keywords = ["update", "change", "correct", "fix", "edit", "wrong", "mistake", "go back"]
        is_update_request = any(kw in user_lower for kw in update_keywords)

        if not is_update_request:
            return None

        field_aliases = {
            "full_name":        ["name", "full name", "my name"],
            "date_of_birth":    ["date of birth", "dob", "birth", "birthday", "age"],
            "gender":           ["gender", "sex"],
            "father_name":      ["father", "dad", "husband", "father name", "husband name"],
            "aadhaar_number":   ["aadhaar", "aadhar", "aadhaar number", "aadhar number"],
            "mobile_number":    ["mobile", "phone", "number", "mobile number", "phone number"],
            "email":            ["email", "mail", "email address"],
            "house_no":         ["house", "door", "house number", "door number"],
            "street":           ["street", "area", "road", "lane"],
            "village":          ["village", "town", "city", "village name"],
            "district":         ["district"],
            "state":            ["state"],
            "pin_code":         ["pin", "pincode", "pin code", "postal code", "zip"],
            "family_members":   ["family", "members", "family members", "family size"],
            "annual_income":    ["income", "salary", "annual income", "earnings"],
            "caste_category":   ["caste", "category", "caste category"],
            "bpl_apl":          ["bpl", "apl", "poverty", "bpl status", "apl status"],
            "ifsc_code":        ["ifsc", "ifsc code"],
            "account_number":   ["account", "bank account", "account number"],
            "account_holder":   ["account holder", "account name"],
            "bank_name":        ["bank", "bank name"],
        }

        for field in self.fields:
            field_id = field["id"]
            aliases = field_aliases.get(field_id, [field_id.replace("_", " ")])

            if any(alias in user_lower for alias in aliases):
                if field_id in self.form_state:
                    field_index = next(i for i, f in enumerate(self.fields) if f["id"] == field_id)
                    self.current_field_index = field_index
                    del self.form_state[field_id]
                    self.last_error = None
                    return (
                        f"Sure! I've cleared your {field['label']}. "
                        f"{field['question']}"
                    )
                else:
                    return (
                        f"You haven't filled {field['label']} yet — "
                        f"we'll get to it shortly!"
                    )

        filled_fields = ", ".join([
            f["label"] for f in self.fields
            if f["id"] in self.form_state
        ])
        return (
            f"Which field would you like to update? "
            f"You have filled: {filled_fields}. "
            f"Please say something like 'update my name' or 'change my mobile number'."
        )