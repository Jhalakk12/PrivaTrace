import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from services.redaction import RedactionService

PASS = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"

def check(label, actual, expected):
    ok = actual == expected
    print(f"{'  OK' if ok else 'FAIL'}  {label}")
    print(f"       expected: {expected}")
    print(f"       got:      {actual}")
    return ok

all_ok = True

# --- detect_language ---
all_ok &= check("EN only", RedactionService.detect_language("Name: John Carter, Email: john@example.com"), ["en"])
# Pure Devanagari (no Latin chars at all) -> ['hi'] only
all_ok &= check("HI only (pure Devanagari)", RedactionService.detect_language("\u0928\u093e\u092e: \u0905\u092e\u093f\u0924 \u0936\u0930\u094d\u092e\u093e, \u092b\u093c\u094b\u0928: \u0967\u0968\u0969\u096a\u096b\u096c\u096d\u096e\u096f\u0966"), ["hi"])
# Hindi doc with romanised email -> both scripts -> ['en', 'hi'] is correct
all_ok &= check("HI doc + Latin email -> both", RedactionService.detect_language("\u0928\u093e\u092e: \u0905\u092e\u093f\u0924, \u0908\u092e\u0947\u0932: amit@example.in"), ["en", "hi"])
all_ok &= check("Mixed",   RedactionService.detect_language("Name: John\nनाम: अमित\nPhone: 9876543210"), ["en", "hi"])

# --- analyze + redact mixed text ---
text = "Name: John Carter\nनाम: अमित शर्मा\nEmail: john@example.com"
results = RedactionService.analyze_text(text)
pii = RedactionService.get_pii_map(text, results)
entities_found = {p["text"] for p in pii}
print("\nPII detected in mixed text:")
for p in pii:
    print(f"  [{p['entity_type']}] \"{p['text']}\"")

redacted, _ = RedactionService.redact_text_with_tokens(text, pii)
print(f"\nRedacted:\n{redacted}")

# Assertions on mixed redaction
en_person_found = any("John Carter" in p["text"] or "John" in p["text"] for p in pii)
hi_person_found = any("अमित" in p["text"] for p in pii)
email_found     = any("john@example.com" in p["text"] for p in pii)

all_ok &= check("EN person detected",  en_person_found, True)
all_ok &= check("HI person detected",  hi_person_found, True)
all_ok &= check("Email detected",      email_found,     True)
all_ok &= check("No raw email in redacted", "john@example.com" not in redacted, True)

# --- reidentify round-trip ---
restored = RedactionService.reidentify_text(redacted, pii)
all_ok &= check("Round-trip restores email", "john@example.com" in restored, True)

print(f"\n{'All tests passed!' if all_ok else 'Some tests FAILED.'}")
sys.exit(0 if all_ok else 1)
