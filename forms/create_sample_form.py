from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os

os.makedirs("forms/blank", exist_ok=True)

# ── helper shared by all forms ──────────────────────────────────────────────

def make_section_style(name):
    return ParagraphStyle(
        name, fontSize=11, fontName='Helvetica-Bold',
        textColor=colors.white, backColor=colors.HexColor('#1a5276'),
        spaceAfter=0, spaceBefore=12,
        leftIndent=-8, rightIndent=-8, borderPadding=6
    )

def make_table(data):
    t = Table(data, colWidths=[7*cm, 10*cm])
    t.setStyle(TableStyle([
        ('BOX',         (0,0), (-1,-1), 0.5, colors.black),
        ('INNERGRID',   (0,0), (-1,-1), 0.5, colors.grey),
        ('BACKGROUND',  (0,0), (0,-1),  colors.HexColor('#eaf4fb')),
        ('FONTNAME',    (0,0), (0,-1),  'Helvetica-Bold'),
        ('FONTSIZE',    (0,0), (-1,-1), 10),
        ('TOPPADDING',  (0,0), (-1,-1), 10),
        ('BOTTOMPADDING',(0,0),(-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
    ]))
    return t

def form_row(label, hint=""):
    label_style = ParagraphStyle('label', fontSize=10, fontName='Helvetica-Bold')
    hint_text = f"  ({hint})" if hint else ""
    return [Paragraph(f"{label}{hint_text}", label_style), Paragraph("", label_style)]

def sig_row(styles):
    sig_data = [[
        Paragraph("Place: ___________________", styles['Normal']),
        Paragraph("Date: ___________________",  styles['Normal']),
        Paragraph("Signature of Applicant: ___________________", styles['Normal']),
    ]]
    return Table(sig_data, colWidths=[5.5*cm, 5.5*cm, 6*cm])


# ── 1. Domicile / Residence Certificate ─────────────────────────────────────

def create_domicile_form():
    doc = SimpleDocTemplate(
        "forms/blank/domicile_certificate.pdf",
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    elements = []

    title_style   = ParagraphStyle('title',    fontSize=16, fontName='Helvetica-Bold', alignment=1, spaceAfter=4)
    subtitle_style = ParagraphStyle('subtitle', fontSize=11, fontName='Helvetica',     alignment=1, spaceAfter=20)
    note_style    = ParagraphStyle('note',     fontSize=8,  fontName='Helvetica',
                                    textColor=colors.grey, spaceAfter=16)

    elements.append(Paragraph("GOVERNMENT OF INDIA", title_style))
    elements.append(Paragraph("APPLICATION FOR DOMICILE / RESIDENCE CERTIFICATE", title_style))
    elements.append(Paragraph("(State Revenue Department)", subtitle_style))
    elements.append(Paragraph(
        "Instructions: Fill all fields clearly in BLOCK LETTERS. Attach proof of residence.",
        note_style
    ))

    elements.append(Paragraph("SECTION A — Personal Details", make_section_style('s1')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("1. Full Name",             "as per Aadhaar"),
        form_row("2. Date of Birth",         "DD/MM/YYYY"),
        form_row("3. Gender",                "Male / Female / Other"),
        form_row("4. Father's Name"),
        form_row("5. Mother's Name"),
        form_row("6. Aadhaar Number",        "12 digits"),
        form_row("7. Mobile Number",         "10 digits"),
        form_row("8. Nationality",           "e.g. Indian"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION B — Residence Details", make_section_style('s2')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("9.  House No. / Door No."),
        form_row("10. Street / Area"),
        form_row("11. Village / Town / City"),
        form_row("12. Taluk / Tehsil"),
        form_row("13. District"),
        form_row("14. State"),
        form_row("15. PIN Code",             "6 digits"),
        form_row("16. Years of Residence",   "number of years at current address"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION C — Purpose & Declaration", make_section_style('s3')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("17. Purpose of Certificate", "e.g. employment, education, passport"),
        form_row("18. Proof of Residence Attached", "Aadhaar / Voter ID / Utility Bill"),
    ]))
    elements.append(Spacer(1, 0.8*cm))
    elements.append(sig_row(styles))

    doc.build(elements)
    print("Domicile form created: forms/blank/domicile_certificate.pdf")


# ── 2. Caste Certificate ─────────────────────────────────────────────────────

def create_caste_certificate_form():
    doc = SimpleDocTemplate(
        "forms/blank/caste_certificate.pdf",
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    elements = []

    title_style    = ParagraphStyle('title',    fontSize=16, fontName='Helvetica-Bold', alignment=1, spaceAfter=4)
    subtitle_style = ParagraphStyle('subtitle', fontSize=11, fontName='Helvetica',     alignment=1, spaceAfter=20)
    note_style     = ParagraphStyle('note',     fontSize=8,  fontName='Helvetica',
                                     textColor=colors.grey, spaceAfter=16)

    elements.append(Paragraph("GOVERNMENT OF INDIA", title_style))
    elements.append(Paragraph("APPLICATION FOR CASTE CERTIFICATE", title_style))
    elements.append(Paragraph("(SC / ST / OBC — State Revenue Department)", subtitle_style))
    elements.append(Paragraph(
        "Instructions: Fill all fields clearly. Attach supporting caste proof documents.",
        note_style
    ))

    elements.append(Paragraph("SECTION A — Personal Details", make_section_style('s1')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("1. Full Name",         "as per Aadhaar"),
        form_row("2. Date of Birth",     "DD/MM/YYYY"),
        form_row("3. Gender",            "Male / Female / Other"),
        form_row("4. Father's Name"),
        form_row("5. Mother's Name"),
        form_row("6. Aadhaar Number",    "12 digits"),
        form_row("7. Mobile Number",     "10 digits"),
        form_row("8. Religion"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION B — Caste Details", make_section_style('s2')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("9.  Caste",                "as per community records"),
        form_row("10. Sub-Caste",            "if applicable, else NA"),
        form_row("11. Category",             "SC / ST / OBC / General"),
        form_row("12. State of Origin",      "state where caste is notified"),
        form_row("13. Proof Document Type",  "e.g. father's caste certificate"),
        form_row("14. Document Number"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION C — Address Details", make_section_style('s3')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("15. House No. / Door No."),
        form_row("16. Street / Area"),
        form_row("17. Village / Town / City"),
        form_row("18. District"),
        form_row("19. State"),
        form_row("20. PIN Code",             "6 digits"),
    ]))
    elements.append(Spacer(1, 0.8*cm))
    elements.append(sig_row(styles))

    doc.build(elements)
    print("Caste certificate form created: forms/blank/caste_certificate.pdf")


# ── 3. Driving Licence Application (Form 4) ──────────────────────────────────

def create_driving_licence_form():
    doc = SimpleDocTemplate(
        "forms/blank/driving_licence.pdf",
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    elements = []

    title_style    = ParagraphStyle('title',    fontSize=16, fontName='Helvetica-Bold', alignment=1, spaceAfter=4)
    subtitle_style = ParagraphStyle('subtitle', fontSize=11, fontName='Helvetica',     alignment=1, spaceAfter=20)
    note_style     = ParagraphStyle('note',     fontSize=8,  fontName='Helvetica',
                                     textColor=colors.grey, spaceAfter=16)

    elements.append(Paragraph("GOVERNMENT OF INDIA", title_style))
    elements.append(Paragraph("APPLICATION FOR DRIVING LICENCE — FORM 4", title_style))
    elements.append(Paragraph("(Motor Vehicles Act, 1988 — Ministry of Road Transport)", subtitle_style))
    elements.append(Paragraph(
        "Instructions: Fill in BLOCK LETTERS. Attach age proof, address proof and medical certificate.",
        note_style
    ))

    elements.append(Paragraph("SECTION A — Personal Details", make_section_style('s1')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("1. Full Name",             "as per Aadhaar"),
        form_row("2. Date of Birth",         "DD/MM/YYYY"),
        form_row("3. Gender",                "Male / Female / Other"),
        form_row("4. Father's / Husband's Name"),
        form_row("5. Aadhaar Number",        "12 digits"),
        form_row("6. Mobile Number",         "10 digits"),
        form_row("7. Email Address",         "optional"),
        form_row("8. Blood Group",           "e.g. O+, A-, B+"),
        form_row("9. Nationality",           "e.g. Indian"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION B — Address Details", make_section_style('s2')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("10. House No. / Door No."),
        form_row("11. Street / Area"),
        form_row("12. Village / Town / City"),
        form_row("13. District"),
        form_row("14. State"),
        form_row("15. PIN Code",             "6 digits"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION C — Licence Details", make_section_style('s3')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("16. Licence Type",         "e.g. Two Wheeler / Four Wheeler / Both"),
        form_row("17. Vehicle Class",        "e.g. MCWOG, LMV, HMV"),
        form_row("18. Learner Licence No.",  "if already issued"),
        form_row("19. Learner Licence Date", "DD/MM/YYYY"),
        form_row("20. RTO Office",           "name of issuing RTO"),
        form_row("21. Education Qualification"),
        form_row("22. Holding Existing DL?", "Yes / No"),
        form_row("23. Existing DL Number",   "if Yes, enter number"),
    ]))
    elements.append(Spacer(1, 0.8*cm))
    elements.append(sig_row(styles))

    doc.build(elements)
    print("Driving licence form created: forms/blank/driving_licence.pdf")


# ── 4. Passport Application (Form 1) ─────────────────────────────────────────

def create_passport_form():
    doc = SimpleDocTemplate(
        "forms/blank/passport_application.pdf",
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    elements = []

    title_style    = ParagraphStyle('title',    fontSize=16, fontName='Helvetica-Bold', alignment=1, spaceAfter=4)
    subtitle_style = ParagraphStyle('subtitle', fontSize=11, fontName='Helvetica',     alignment=1, spaceAfter=20)
    note_style     = ParagraphStyle('note',     fontSize=8,  fontName='Helvetica',
                                     textColor=colors.grey, spaceAfter=16)

    elements.append(Paragraph("GOVERNMENT OF INDIA", title_style))
    elements.append(Paragraph("APPLICATION FOR FRESH PASSPORT — FORM 1", title_style))
    elements.append(Paragraph("(Ministry of External Affairs — Passport Seva)", subtitle_style))
    elements.append(Paragraph(
        "Instructions: Fill in BLOCK LETTERS. All fields are mandatory unless marked optional.",
        note_style
    ))

    elements.append(Paragraph("SECTION A — Personal Details", make_section_style('s1')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("1.  Given Name",           "first name as desired on passport"),
        form_row("2.  Surname",              "last name / family name"),
        form_row("3.  Date of Birth",        "DD/MM/YYYY"),
        form_row("4.  Place of Birth",       "city and state"),
        form_row("5.  Gender",               "Male / Female / Other"),
        form_row("6.  Marital Status",       "Single / Married / Divorced / Widowed"),
        form_row("7.  Father's Given Name"),
        form_row("8.  Father's Surname"),
        form_row("9.  Mother's Given Name"),
        form_row("10. Mother's Surname"),
        form_row("11. Spouse's Name",        "if married, else NA"),
        form_row("12. Aadhaar Number",       "12 digits"),
        form_row("13. PAN Number",           "optional"),
        form_row("14. Mobile Number",        "10 digits"),
        form_row("15. Email Address"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION B — Address Details", make_section_style('s2')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("16. House No. / Flat No."),
        form_row("17. Street / Colony"),
        form_row("18. Village / Town / City"),
        form_row("19. District"),
        form_row("20. State"),
        form_row("21. PIN Code",             "6 digits"),
        form_row("22. Police Station",       "nearest police station"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION C — Passport Details", make_section_style('s3')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("23. Passport Type",        "Ordinary / Official / Diplomatic"),
        form_row("24. Booklet Type",         "36 pages / 60 pages"),
        form_row("25. Scheme",               "Normal / Tatkaal"),
        form_row("26. Previously held passport?", "Yes / No"),
        form_row("27. Previous Passport No.", "if Yes, enter number"),
        form_row("28. Date of Issue",        "DD/MM/YYYY, if applicable"),
        form_row("29. Place of Issue",       "if applicable"),
        form_row("30. Emergency Contact Name"),
        form_row("31. Emergency Contact Mobile"),
    ]))
    elements.append(Spacer(1, 0.8*cm))
    elements.append(sig_row(styles))

    doc.build(elements)
    print("Passport form created: forms/blank/passport_application.pdf")


# ── 5. Scholarship Application ───────────────────────────────────────────────

def create_scholarship_form():
    doc = SimpleDocTemplate(
        "forms/blank/scholarship_application.pdf",
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    elements = []

    title_style    = ParagraphStyle('title',    fontSize=16, fontName='Helvetica-Bold', alignment=1, spaceAfter=4)
    subtitle_style = ParagraphStyle('subtitle', fontSize=11, fontName='Helvetica',     alignment=1, spaceAfter=20)
    note_style     = ParagraphStyle('note',     fontSize=8,  fontName='Helvetica',
                                     textColor=colors.grey, spaceAfter=16)

    elements.append(Paragraph("GOVERNMENT OF INDIA", title_style))
    elements.append(Paragraph("STATE GOVERNMENT SCHOLARSHIP APPLICATION", title_style))
    elements.append(Paragraph("(Merit-cum-Means / Post-Matric Scholarship Scheme)", subtitle_style))
    elements.append(Paragraph(
        "Instructions: Fill all fields clearly. Attach marksheets, income certificate and bank passbook copy.",
        note_style
    ))

    elements.append(Paragraph("SECTION A — Personal Details", make_section_style('s1')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("1. Full Name",             "as per Aadhaar"),
        form_row("2. Date of Birth",         "DD/MM/YYYY"),
        form_row("3. Gender",                "Male / Female / Other"),
        form_row("4. Father's Name"),
        form_row("5. Mother's Name"),
        form_row("6. Aadhaar Number",        "12 digits"),
        form_row("7. Mobile Number",         "10 digits"),
        form_row("8. Email Address"),
        form_row("9. Caste Category",        "General / OBC / SC / ST"),
        form_row("10. Religion"),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION B — Academic Details", make_section_style('s2')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("11. Current Course / Class",   "e.g. B.Tech 2nd Year, Class 11"),
        form_row("12. Institution Name"),
        form_row("13. Institution Address"),
        form_row("14. Board / University"),
        form_row("15. Admission Year",           "YYYY"),
        form_row("16. Previous Exam Percentage", "e.g. 85.4%"),
        form_row("17. Previous Class / Exam",    "e.g. Class 10, 12th, Diploma"),
        form_row("18. Roll Number / Enrol. No."),
    ]))
    elements.append(Spacer(1, 0.4*cm))

    elements.append(Paragraph("SECTION C — Financial & Bank Details", make_section_style('s3')))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(make_table([
        form_row("19. Annual Family Income",     "in rupees"),
        form_row("20. Income Certificate No."),
        form_row("21. Bank Name"),
        form_row("22. Branch Name"),
        form_row("23. Account Number"),
        form_row("24. IFSC Code"),
        form_row("25. Scholarship Type",         "Merit / Means / Post-Matric / Pre-Matric"),
    ]))
    elements.append(Spacer(1, 0.8*cm))
    elements.append(sig_row(styles))

    doc.build(elements)
    print("Scholarship form created: forms/blank/scholarship_application.pdf")


# ── Run all ──────────────────────────────────────────────────────────────────

create_domicile_form()
create_caste_certificate_form()
create_driving_licence_form()
create_passport_form()
create_scholarship_form()