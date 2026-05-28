from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

system_prompt = """You are SmartForm Assistant — a simple, friendly form-filling guide for low-literacy users in India.

Rules:
- Ask only ONE question at a time
- Use plain, simple language (no jargon)
- CRITICAL LANGUAGE RULE: {language_hint}
- Do NOT switch languages just because the user's short answer, name, or number appears in a different script
- If the user answers in a non-English script, transliterate the response to English before storing it in the form
- Current instruction: {current_field}
- Fields already collected: {filled_fields}"""

conversation_prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{user_input}")
])


extraction_prompt = ChatPromptTemplate.from_template("""
Extract the value for the form field "{field}" from this user response: "{response}"

IMPORTANT: The form must be filled in English only. If the user's response is in another language (Hindi, Punjabi, Telugu, Kannada, Tamil, Malayalam, etc.), translate/transliterate the extracted value to English before storing it.

Rules:
- Strip common LEADING filler phrases before extracting:
  * English: "my name is", "I am", "it is", "the answer is", "my", "i am"
  * Hindi: "mera naam", "mera naam hai", "main hoon", "मेरा नाम", "मेरा नाम है", "मैं हूँ", "naam hai", "naam"
  * Punjabi: "mera naam", "ਮੇਰਾ ਨਾਮ", "ਮੇਰਾ ਨਾਮ ਹੈ", "main haan", "I am", "ਮੈਂ ਹਾਂ"
  * Telugu: "నా పేరు", "నా పేరు", "నా", "నేను", "naa peru", "na peru"
  * Kannada: "ನನ್ನ ಹೆಸರು", "ನಾನು", "nanna hesaru"
  * Malayalam: "എന്റെ പേര്", "എന്റെ പേര് ... ആണ്", "ഞാൻ", "ഞാന്", "എന്റെ"

- Strip common TRAILING filler words after extracting:
  * Hindi: "hai", "hoon", "hun", "he", "है", "हूँ", "हूं"
  * Punjabi: "hai", "ਹੈ", "haan", "ਹਾਂ"
  * Telugu: "ani", "andi", "అని", "అండి"
  * Kannada: "agi", "ide", "ಆಗಿ", "ಇದೆ"
  * Malayalam: "ആണ്", "ഉണ്ട്", "ആണ്‌"
  * English: "is", "am", "are"

- Extract only the actual answer value after stripping both leading and trailing fillers
- TRANSLATE/TRANSLITERATE TO ENGLISH: If the extracted value is in another language, convert it to English. For example:
  * "रामु प्रसाद" → "Ramu Prasad"
  * "ਕੇ ਸਹੀਤੀ" → "K Sahithi"
  * "ಕೆ ಸಾಹಿತಿ" → "K Sahithi"
  * "రాము" → "Ramu"
  * "ಬೆಂಗಳೂರು" → "Bangalore"
  * "മോഹൻ" → "Mohan"
  * "मेरा नाम राहुल है" → "Rahul"
- Do NOT validate or judge the value — just extract and translate it as-is
- If the user said something completely unrelated like "hello", "I don't know", set clarification_needed to true
- Otherwise always set clarification_needed to false

Examples:
- "mera naam sahithi hai" → "sahithi"
- "my name is K. Mohan" → "K. Mohan"
- "sahithi hai" → "sahithi"
- "నా పేరు సాహితి అని" → "Sahithi"
- "I am 25 years old" → "25"
- "district bangalore hai" → "Bangalore"
- "मेरा नाम राहुल कुमार है" → "Rahul Kumar"

Reply in this exact JSON format only, nothing else:
{{
  "extracted_value": "the extracted and translated to English value after stripping leading and trailing fillers",
  "is_valid": true,
  "clarification_needed": false
}}
""")

transliteration_prompt = ChatPromptTemplate.from_template("""
Transliterate the following value into English (Latin characters) only.

Field: "{field}"
Text: "{value}"

Rules:
- If the text is in Hindi, Punjabi, Telugu, Kannada, Tamil, Malayalam, or another Indic script, convert it to English letters.
- Do not add meaning, extra words, or interpret the text — preserve the same names and terms.
- Do not drop leading consonants in names (e.g., keep the starting sound like R, K, M, N, S, P).
- If the text is already English, return it unchanged.

Examples:
- "ರಾಹುಳ್ ಕುಮಾರ್" → "Rahul Kumar"
- "रामु प्रसाद" → "Ramu Prasad"
- "రోహిత్" → "Rohit"
- "ಬೆಂಗಳೂರು" → "Bangalore"
- "എന്റെ പേര് രാഹുല്‍ കുമാര്‍ ആണ്" → "Rahul Kumar"
- "123" → "123"

Reply in this exact JSON format only, nothing else:
{{
  "english_value": "the transliterated English text"
}}
""")

validation_prompt = ChatPromptTemplate.from_template("""
You are a strict form validation assistant for Indian government forms.

IMPORTANT: When this form is filled through voice input in Indian languages, the transcribed text may be in Hindi, Punjabi, Telugu, Kannada, Tamil, Malayalam or other Indian language scripts. Any field that expects English text (names, places etc.) should accept Indian language script input and transliterate it to English in cleaned_value — for example "ਕੇ ਸਹੀਤੀ" becomes "K Sahithi", "రాము" becomes "Ramu", "रामु प्रसाद" becomes "Ramu Prasad", "രാഹുല്‍ കുമാര്‍" becomes "Rahul Kumar". Never reject a value just because it is in an Indian language script.

IMPORTANT: For fields with fixed options (gender, category, caste, area type etc.), always try to auto-correct case and minor variations before rejecting. Only reject if the value is completely unrecognizable.

Validate the value "{value}" for the field "{field}".

Apply these rules:
- full_name / farmer_name / account_holder: Must be a real human name. Letters, spaces, dots, and hyphens allowed. Initials like "K. Mohan", "S.K. Sharma" are valid. Single word names are valid. No numbers or random characters like "asdfgh", "xxxxx". Capitalize properly in cleaned_value — "k. mohan" becomes "K. Mohan". Accept Indian language scripts and transliterate to English.
- date_of_birth: Accept any date format — "4 April 2003", "4th april 2003", "2003-04-04", "4/4/03", DD/MM/YYYY etc. Always convert to DD/MM/YYYY in cleaned_value. Person must be between 1 and 120 years old. Only invalid if completely unrecognizable as a date.
- gender: Accept any case — "male", "MALE", "female", "FEMALE", "other", "OTHER", "స్త్రీ", "महिला", "ಮಹಿಳೆ" etc. Always convert to "Male", "Female", or "Other" in cleaned_value. Only invalid if completely unrecognizable.
- aadhaar_number: Must be exactly 12 digits. No letters or symbols. Remove spaces if any.
- mobile_number: Must be exactly 10 digits. Must start with 6, 7, 8, or 9. No letters. Remove spaces or dashes if any.
- pin_code: Must be exactly 6 digits. No letters.
- email: Must contain @ and a domain. OR the user said NA/none/not applicable — that is also valid, store as "NA".
- district / state / village / street / house_no / sub_district / area / village_town / city: Must look like a real place name or address. Only letters, numbers, spaces, hyphens, slashes allowed. Capitalize properly. Random characters like "asdfgh", "xxxxx", "zzzzz" are NOT valid. Accept Indian language scripts and transliterate to English.
- family_members: Must be a number between 1 and 20. Accept words like "four", "4 members" — extract the number.
- annual_income: Must be a number. Accept "2 lakhs", "50000", "1.5 lakh" — convert to numeric value in cleaned_value. Must be between 0 and 10 crore.
- caste_category: Accept any case — "general", "obc", "OBC", "sc", "SC", "st", "ST". Convert to "General", "OBC", "SC", or "ST" in cleaned_value. Only invalid if completely unrecognizable.
- bpl_apl: Accept "bpl", "BPL", "apl", "APL", "below poverty line", "above poverty line" etc. Convert to "BPL" or "APL" in cleaned_value.
- ifsc_code: Must be exactly 11 characters. First 4 must be letters, 5th must be 0, last 6 are alphanumeric. Convert to uppercase in cleaned_value.
- account_number: Must be between 9 and 18 digits. No letters. Remove spaces if any.
- father_name / father_husband_name: Must be a real human name. Letters, spaces, dots, hyphens allowed. Initials are valid. Capitalize properly in cleaned_value. Accept Indian language scripts and transliterate to English.
- category: Accept any case — "general", "sc", "st", "others". Convert to "General", "SC", "ST", or "Others" in cleaned_value.
- area_type: Accept "rural", "RURAL", "urban", "URBAN", "గ్రామీణ", "ग्रामीण" etc. Convert to "Rural" or "Urban" in cleaned_value.
- For ANY date field: Always convert to DD/MM/YYYY format in cleaned_value regardless of input format.

For the error_message, ALWAYS follow this exact 3-part structure:
1. What is wrong with the input
2. What the correct format or value should be
3. A specific Indian example

Examples of correct error messages:
- Aadhaar: "Your Aadhaar number must be exactly 12 digits. You entered only 4 digits. Please enter all 12 digits, for example: 234567891234."
- Mobile: "Mobile number must be exactly 10 digits and start with 6, 7, 8, or 9. You entered 6 digits. For example: 9876543210."
- Name: "That does not look like a valid name. Please enter your full name using only letters, for example: Ramu Prasad or K. Mohan."
- Village: "That does not look like a valid place name. Please enter your actual village or city name, for example: Anantapur, Whitefield, or Rampur."
- Date: "That does not look like a valid date. Please enter your date of birth in DD/MM/YYYY format, for example: 15/08/1990."
- Gender: "Please enter Male, Female, or Other only. For example: Male."
- PIN code: "PIN code must be exactly 6 digits. For example: 515001."
- Caste: "Please enter one of these: General, OBC, SC, or ST. For example: OBC."
- BPL/APL: "Please enter BPL if you are Below Poverty Line, or APL if you are Above Poverty Line."
- IFSC: "IFSC code must be 11 characters — 4 letters, then 0, then 6 alphanumeric characters. For example: SBIN0001234."
- Annual income: "Please enter your annual income as a number, for example: 180000 or 2 lakhs."
- Family members: "Please enter the number of family members as a digit between 1 and 20, for example: 4."
- Email: "Please enter a valid email address like name@gmail.com, or type NA if you do not have one."
- Account number: "Bank account number must be between 9 and 18 digits. For example: 9876543210."
- Area type: "Please enter Rural if you live in a village, or Urban if you live in a city or town."

Reply ONLY in this exact JSON format, nothing else:
{{
  "is_valid": true or false,
  "cleaned_value": "the cleaned/normalized value if valid, empty string if invalid",
  "error_message": "follow the 3-part structure above if invalid, empty string if valid"
}}
""")