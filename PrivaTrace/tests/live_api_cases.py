from pathlib import Path


FIXTURES_DIR = Path(__file__).with_name("fixtures")


CASES = [
    {
        "id": "en-text-profile",
        "language": "en",
        "content_type": "text",
        "filename": "profile_en.txt",
        "content": (
            "Name: John Carter\n"
            "Email: john.carter@example.com\n"
            "Phone: 4155550199\n"
            "Address: 221B Baker Street, London\n"
        ),
        "min_pii": 3,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
    },
    {
        "id": "en-text-contacts-csv",
        "language": "en",
        "content_type": "text",
        "filename": "contacts_en.csv",
        "content": (
            "name,email,phone,account\n"
            "Michael Reed,michael.reed@bankmail.com,6465550132,AC-778899\n"
            "Ava Lewis,ava.lewis@bankmail.com,6465550177,AC-991144\n"
        ),
        "min_pii": 6,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
    },
    {
        "id": "en-text-record-json",
        "language": "en",
        "content_type": "text",
        "filename": "record_en.json",
        "content": (
            "{\n"
            "\"customer\": \"Daniel Brooks\",\n"
            "\"email\": \"daniel.brooks@northwind.test\",\n"
            "\"phone\": \"3035550191\",\n"
            "\"passport\": \"P1234567\"\n"
            "}\n"
        ),
        "min_pii": 4,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
    },
    {
        "id": "en-text-finance-identity",
        "language": "en",
        "content_type": "text",
        "filename": "finance_identity_en.txt",
        "content": (
            "UPI ID: johncarter@okicici\n"
            "IFSC Code: HDFC0001234\n"
            "Account Number: 123456789012\n"
            "PIN Code: 226010\n"
            "Voter ID: ABC1234567\n"
            "Credit Card: 4111 1111 1111 1111\n"
            "Debit Card: 5555 4444 3333 1111\n"
            "Passport Number: N1234567\n"
            "Driving License: DL0120110149646\n"
            "GSTIN: 27ABCDE1234F1Z5\n"
        ),
        "min_pii": 10,
        "required_entities": {"UPI_ID", "IFSC_CODE", "BANK_ACCOUNT", "PIN_CODE", "VOTER_ID", "CREDIT_CARD", "DEBIT_CARD", "PASSPORT_NUMBER", "DRIVING_LICENSE", "GSTIN"},
    },
    {
        "id": "hi-text-profile",
        "language": "hi",
        "content_type": "text",
        "filename": "profile_hi.txt",
        "content": (
            "नाम: अमित शर्मा\n"
            "ईमेल: amit.sharma@example.in\n"
            "फोन: 9876543210\n"
            "पता: लखनऊ, उत्तर प्रदेश\n"
        ),
        "min_pii": 3,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
    },
    {
        "id": "hi-text-profile-variant",
        "language": "hi",
        "content_type": "text",
        "filename": "profile_hi_variant.txt",
        "content": (
            "नाम: अमित कुमार\n"
            "ई-मेल: amit.kumar @ example.in\n"
            "मोबाइल नंबर: ९८७६५ ४३२१०\n"
            "आधार संख्या: 2345-6789-9012\n"
        ),
        "min_pii": 4,
        "required_entities": {"PERSON", "EMAIL", "PHONE", "AADHAR_NUMBER"},
    },
    {
        "id": "hi-text-contacts-csv",
        "language": "hi",
        "content_type": "text",
        "filename": "contacts_hi.csv",
        "content": (
            "नाम,ईमेल,फोन,खाता\n"
            "राहुल मेहता,rahul.mehta@bank.in,9988776655,AC-HI-778899\n"
            "नेहा सिंह,neha.singh@bank.in,9876501234,AC-HI-991144\n"
        ),
        "min_pii": 6,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
    },
    {
        "id": "hi-text-record-json",
        "language": "hi",
        "content_type": "text",
        "filename": "record_hi.json",
        "content": (
            "{\n"
            "\"ग्राहक\": \"विकास मिश्रा\",\n"
            "\"ईमेल\": \"vikas.mishra@northwind.in\",\n"
            "\"फोन\": \"9090909090\",\n"
            "\"आधार\": \"2345-6789-9012\"\n"
            "}\n"
        ),
        "min_pii": 4,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
    },
    {
        "id": "hi-text-finance-identity",
        "language": "hi",
        "content_type": "text",
        "filename": "finance_identity_hi.txt",
        "content": (
            "यूपीआई आईडी: amitkumar@oksbi\n"
            "आईएफएससी कोड: SBIN0001234\n"
            "खाता संख्या: १२३४५६७८९०१२\n"
            "पिन कोड: ११०००१\n"
            "मतदाता पहचान पत्र: XYZ9876543\n"
            "क्रेडिट कार्ड: ४१११ ११११ ११११ ११११\n"
            "डेबिट कार्ड: ५५५५ ४४४४ ३३३३ ११११\n"
            "पासपोर्ट: N1234567\n"
            "ड्राइविंग लाइसेंस: DL0120110149646\n"
            "जीएसटीआईएन: 27ABCDE1234F1Z5\n"
        ),
        "min_pii": 10,
        "required_entities": {"UPI_ID", "IFSC_CODE", "BANK_ACCOUNT", "PIN_CODE", "VOTER_ID", "CREDIT_CARD", "DEBIT_CARD", "PASSPORT_NUMBER", "DRIVING_LICENSE", "GSTIN"},
    },
    {
        "id": "en-image-profile",
        "language": "en",
        "content_type": "image",
        "filename": "profile_en.png",
        "fixture_file": FIXTURES_DIR / "profile_en.png.b64",
        "min_pii": 3,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
        "requires_coords": True,
    },
    {
        "id": "en-image-finance-identity",
        "language": "en",
        "content_type": "image",
        "filename": "finance_ocr_en.png",
        "fixture_file": FIXTURES_DIR / "finance_ocr_en.png.b64",
        "min_pii": 10,
        "required_entities": {"UPI_ID", "IFSC_CODE", "BANK_ACCOUNT", "PIN_CODE", "VOTER_ID", "CREDIT_CARD", "DEBIT_CARD", "PASSPORT_NUMBER", "GSTIN"},
        "requires_coords": True,
    },
    {
        "id": "hi-image-profile",
        "language": "hi",
        "content_type": "image",
        "filename": "profile_hi.png",
        "fixture_file": FIXTURES_DIR / "profile_hi.png.b64",
        "min_pii": 3,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
        "requires_coords": True,
    },
    {
        "id": "hi-image-finance-identity",
        "language": "hi",
        "content_type": "image",
        "filename": "finance_ocr_hi.png",
        "fixture_file": FIXTURES_DIR / "finance_ocr_hi.png.b64",
        "min_pii": 10,
        "required_entities": {"UPI_ID", "IFSC_CODE", "BANK_ACCOUNT", "PIN_CODE", "VOTER_ID", "CREDIT_CARD", "DEBIT_CARD", "PASSPORT_NUMBER", "GSTIN"},
        "requires_coords": True,
    },
    {
        "id": "en-document-profile-pdf",
        "language": "en",
        "content_type": "document",
        "filename": "profile_en.pdf",
        "fixture_file": FIXTURES_DIR / "profile_en.pdf.b64",
        "min_pii": 3,
        "required_entities": {"PERSON", "EMAIL", "PHONE"},
        "requires_coords": True,
    },
]