"""
PrivaTrace — Presentation Builder
Generates PrivaTrace.pptx in the same folder as this script.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn as _qn
from lxml import etree as _etree
import os

OUT_PATH  = os.path.join(os.path.dirname(__file__), "PrivaTrace.pptx")
LOGO_PATH = os.path.join(os.path.dirname(__file__), "logo.png")

# ── Colour palette ────────────────────────────────────────────────────────────
BG_DARK   = RGBColor(0x0D, 0x11, 0x17)   # near-black
ACCENT    = RGBColor(0x00, 0xD4, 0xFF)   # cyan
ACCENT2   = RGBColor(0x7C, 0x3A, 0xED)   # purple
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT     = RGBColor(0xCC, 0xE8, 0xFF)
MUTED     = RGBColor(0x88, 0x99, 0xAA)
GREEN     = RGBColor(0x22, 0xC5, 0x5E)
YELLOW    = RGBColor(0xF5, 0x9E, 0x0B)
RED       = RGBColor(0xEF, 0x44, 0x44)

prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.50)

BLANK = prs.slide_layouts[6]   # completely blank layout


# ── Helpers ───────────────────────────────────────────────────────────────────

def add_rect(slide, l, t, w, h, fill=BG_DARK, line=None):
    shape = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    if line:
        shape.line.color.rgb = line; shape.line.width = Pt(1.2)
    else:
        shape.line.fill.background()
    return shape

def add_text(slide, text, l, t, w, h,
             size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
             italic=False, wrap=True):
    txb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    txb.word_wrap = wrap
    tf = txb.text_frame
    tf.auto_size = None
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return txb

def add_para(tf, text, size=14, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
             space_before=6, bullet_char=""):
    p = tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    if bullet_char:
        run0 = p.add_run()
        run0.text = bullet_char + "  "
        run0.font.size = Pt(size)
        run0.font.color.rgb = ACCENT
        run0.font.bold = True
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return p

def full_bg(slide, color=BG_DARK):
    add_rect(slide, 0, 0, 13.33, 7.50, fill=color)

def _force_run_color(run, hex_color):
    """Bypass PowerPoint theme hyperlink colour by writing solidFill directly into rPr XML."""
    rPr = run._r.get_or_add_rPr()
    # Remove any existing fill elements so nothing conflicts
    for tag in (_qn('a:solidFill'), _qn('a:gradFill'), _qn('a:pattFill'),
                _qn('a:blipFill'), _qn('a:grpFill'), _qn('a:noFill')):
        for el in rPr.findall(tag):
            rPr.remove(el)
    sf  = _etree.SubElement(rPr, _qn('a:solidFill'))
    clr = _etree.SubElement(sf,  _qn('a:srgbClr'))
    clr.set('val', hex_color)
    # Insert at position 0 so it precedes <a:hlinkClick> and wins over theme colour
    rPr.insert(0, sf)

def add_logo(slide):
    """Stamp BML Munjal University logo in the bottom-right footer area."""
    if os.path.exists(LOGO_PATH):
        slide.shapes.add_picture(
            LOGO_PATH,
            left=Inches(11.45),
            top=Inches(7.00),
            width=Inches(1.70),
            height=Inches(0.42),
        )

def accent_bar(slide, y=0.82, color=ACCENT):
    add_rect(slide, 0.55, y, 1.0, 0.06, fill=color)

def section_header(slide, title, subtitle=""):
    full_bg(slide)
    add_rect(slide, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
    add_text(slide, "PrivaTrace", 0.3, 0.12, 4, 0.5,
             size=16, bold=True, color=ACCENT)
    add_text(slide, title, 0.5, 1.5, 12.3, 1.2,
             size=40, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    if subtitle:
        add_text(slide, subtitle, 0.5, 2.8, 12.3, 0.8,
                 size=18, color=MUTED, align=PP_ALIGN.CENTER)

def content_slide(slide, title, left_items, right_items=None,
                  left_title="", right_title=""):
    full_bg(slide)
    add_rect(slide, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
    add_text(slide, "PrivaTrace", 0.3, 0.12, 4, 0.5,
             size=16, bold=True, color=ACCENT)
    add_text(slide, title, 0.5, 0.88, 12.3, 0.6,
             size=26, bold=True, color=WHITE)
    accent_bar(slide, y=1.52)

    if right_items is None:
        # single column
        txb = slide.shapes.add_textbox(
            Inches(0.55), Inches(1.7), Inches(12.2), Inches(5.4))
        txb.word_wrap = True
        tf = txb.text_frame
        tf.word_wrap = True
        first = True
        for item in left_items:
            if first:
                p = tf.paragraphs[0]; first = False
            else:
                p = tf.add_paragraph()
            p.space_before = Pt(6)
            r0 = p.add_run(); r0.text = "▸  "
            r0.font.color.rgb = ACCENT; r0.font.size = Pt(15); r0.font.bold = True
            r = p.add_run(); r.text = item
            r.font.size = Pt(15); r.font.color.rgb = LIGHT
    else:
        # two columns
        if left_title:
            add_text(slide, left_title, 0.55, 1.62, 5.8, 0.4,
                     size=13, bold=True, color=ACCENT)
        txb_l = slide.shapes.add_textbox(
            Inches(0.55), Inches(2.08), Inches(5.8), Inches(5.0))
        txb_l.word_wrap = True
        tf_l = txb_l.text_frame; tf_l.word_wrap = True
        first = True
        for item in left_items:
            if first:
                p = tf_l.paragraphs[0]; first = False
            else:
                p = tf_l.add_paragraph()
            p.space_before = Pt(5)
            r0 = p.add_run(); r0.text = "▸  "
            r0.font.color.rgb = ACCENT; r0.font.size = Pt(14); r0.font.bold = True
            r = p.add_run(); r.text = item
            r.font.size = Pt(14); r.font.color.rgb = LIGHT

        add_rect(slide, 6.66, 1.62, 0.02, 5.5, fill=RGBColor(0x22, 0x2E, 0x40))

        if right_title:
            add_text(slide, right_title, 6.9, 1.62, 6.0, 0.4,
                     size=13, bold=True, color=ACCENT2)
        txb_r = slide.shapes.add_textbox(
            Inches(6.9), Inches(2.08), Inches(6.0), Inches(5.0))
        txb_r.word_wrap = True
        tf_r = txb_r.text_frame; tf_r.word_wrap = True
        first = True
        for item in right_items:
            if first:
                p = tf_r.paragraphs[0]; first = False
            else:
                p = tf_r.add_paragraph()
            p.space_before = Pt(5)
            r0 = p.add_run(); r0.text = "▸  "
            r0.font.color.rgb = ACCENT2; r0.font.size = Pt(14); r0.font.bold = True
            r = p.add_run(); r.text = item
            r.font.size = Pt(14); r.font.color.rgb = LIGHT


def card_row(slide, cards, y=2.0, card_h=3.8):
    """Render a row of equal-width cards."""
    n = len(cards)
    margin = 0.35
    gap = 0.18
    total_w = 13.33 - 2 * margin - gap * (n - 1)
    cw = total_w / n
    for i, (title, lines, color) in enumerate(cards):
        x = margin + i * (cw + gap)
        add_rect(slide, x, y, cw, card_h,
                 fill=RGBColor(0x0F, 0x17, 0x24), line=color)
        add_rect(slide, x, y, cw, 0.08, fill=color)
        add_text(slide, title, x + 0.15, y + 0.15, cw - 0.3, 0.45,
                 size=14, bold=True, color=color)
        txb = slide.shapes.add_textbox(
            Inches(x + 0.15), Inches(y + 0.65),
            Inches(cw - 0.3), Inches(card_h - 0.85))
        txb.word_wrap = True
        tf = txb.text_frame; tf.word_wrap = True
        first = True
        for line in lines:
            if first:
                p = tf.paragraphs[0]; first = False
            else:
                p = tf.add_paragraph()
            p.space_before = Pt(5)
            r = p.add_run(); r.text = "• " + line
            r.font.size = Pt(12.5); r.font.color.rgb = LIGHT


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Title
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
# gradient-ish accent block
add_rect(s, 0, 0, 13.33, 0.08, fill=ACCENT)
add_rect(s, 0, 7.42, 13.33, 0.08, fill=ACCENT2)

add_text(s, "PrivaTrace", 0.5, 1.5, 12.3, 1.4,
         size=68, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(s, "Secure PII Redaction Platform", 0.5, 2.9, 12.3, 0.8,
         size=26, color=ACCENT, align=PP_ALIGN.CENTER)
add_rect(s, 4.5, 3.85, 4.33, 0.06, fill=ACCENT2)
add_text(s, "Multilingual  ·  AI-Powered  ·  Cloud-Native", 0.5, 4.1, 12.3, 0.6,
         size=17, color=MUTED, align=PP_ALIGN.CENTER, italic=True)
add_text(s, "Jhalak Kapila |  BML Munjal University / CSE 2023-2027",
         0.5, 6.5, 12.3, 0.5, size=13, color=MUTED, align=PP_ALIGN.CENTER)
add_text(s, "v4.19  |  April 2026",
         0.5, 6.9, 12.3, 0.5, size=13, color=MUTED, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Problem Statement
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "The Problem", "Why does PII redaction matter?")

cards = [
    ("Data Breaches",
     ["Personal data leaks cost organisations millions",
      "Unredacted documents in cloud storage are a common attack vector",
      "Manual redaction is error-prone and slow"],
     RED),
    ("Compliance Burden",
     ["GDPR, DPDP Act (India), HIPAA require strict PII controls",
      "Penalties for non-compliance are severe",
      "Auditors need proof of redaction, not just policy docs"],
     YELLOW),
    ("Multilingual Gap",
     ["Most tools only handle English",
      "Hindi is India's primary official language (500 M+ speakers)",
      "Mixed-language documents are poorly supported everywhere"],
     ACCENT2),
]
card_row(s, cards, y=3.6, card_h=3.3)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — Literature Review & Research Gap
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "Literature Review & Research Gap", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

# ── Left column: prior art ────────────────────────────────────────────────────
add_text(s, "Existing Approaches", 0.55, 1.62, 5.8, 0.38,
         size=13, bold=True, color=ACCENT)
prior_art = [
    ("Cloud PII APIs\n(AWS Comprehend, GCP DLP, Azure Text Analytics)",
     "Managed, accurate, but data sent to third-party cloud — privacy violation for sensitive docs",
     ACCENT),
    ("Presidio (standalone)\n(Microsoft, 2020)",
     "Strong NER core; no UI, no file pipeline, no multilingual out-of-the-box, no visual redaction",
     ACCENT2),
    ("scrubadub / spaCy + regex",
     "Open-source; English only; manual integration effort; no image/PDF burn-in; no cloud ingest",
     MUTED),
    ("Adobe Acrobat / PDF-Redact-Tools",
     "Manual, UI-driven; no batch processing; no PII detection; no API; English only",
     YELLOW),
    ("Commercial DLP (Smarsh, Vera, Egnyte)",
     "Enterprise black-box; expensive licences; no on-premise LLM; no Hindi support",
     RED),
]
y_pa = 2.07
for title, gap, col in prior_art:
    add_rect(s, 0.55, y_pa, 5.9, 0.75, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_rect(s, 0.55, y_pa, 5.9, 0.07, fill=col)
    add_text(s, title, 0.65, y_pa + 0.09, 5.7, 0.27, size=10, bold=True, color=col)
    add_text(s, gap,   0.65, y_pa + 0.38, 5.7, 0.32, size=9.5, color=MUTED, italic=True)
    y_pa += 0.85

# Divider
add_rect(s, 6.66, 1.62, 0.02, 5.1, fill=RGBColor(0x22, 0x2E, 0x40))

# ── Right column: research gaps ───────────────────────────────────────────────
add_text(s, "Research Gaps Addressed by PrivaTrace", 6.9, 1.62, 6.0, 0.38,
         size=13, bold=True, color=ACCENT2)

gaps = [
    ("No open-source EN+HI pipeline",
     "PrivaTrace runs Presidio EN and HI models together with automatic mixed-document detection",
     ACCENT2),
    ("Visual burn-in largely missing in OSS",
     "PIL pixel-level redaction for PNG/JPG; Poppler page-render → burn-in → PDF export — fully open-source",
     GREEN),
    ("LLM privacy gap",
     "No tool redacts prompts before sending to an LLM; PrivaTrace Secure Chat uniquely keeps PII off the model",
     ACCENT),
    ("Cloud ingest deduplication unsolved",
     "3-layer guard (memory → Redis SET NX EX → S3 metadata) not found in any comparable open tool",
     YELLOW),
    ("Audit & metadata traceability",
     "Bidirectional S3 object metadata linking (original ↔ redacted) enables downstream audit without a DB",
     GREEN),
]
y_g = 2.07
for title, detail, col in gaps:
    add_rect(s, 6.9, y_g, 6.0, 0.75, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_rect(s, 6.9, y_g, 6.0, 0.07, fill=col)
    add_text(s, title,  7.0, y_g + 0.09, 5.8, 0.27, size=10, bold=True, color=col)
    add_text(s, detail, 7.0, y_g + 0.38, 5.8, 0.32, size=9.5, color=MUTED, italic=True)
    y_g += 0.85

# ── References strip ──────────────────────────────────────────────────────────
add_rect(s, 0.4, 6.28, 12.33, 0.64, fill=RGBColor(0x04, 0x09, 0x14))
add_text(s, "References:", 0.55, 6.31, 1.5, 0.22, size=12, bold=True, color=WHITE)

refs_row1 = [
    ("[1] Microsoft Presidio (OSS)",         "https://microsoft.github.io/presidio/"),
    ("[2] AWS Comprehend PII",               "https://docs.aws.amazon.com/comprehend/latest/dg/how-pii.html"),
    ("[3] Google Cloud Sensitive Data Prot.","https://cloud.google.com/sensitive-data-protection"),
    ("[4] Unicode Devanagari Block U+0900",  "https://unicode.org/charts/PDF/U0900.pdf"),
]
refs_row2 = [
    ("[5] India DPDP Act 2023",              "https://www.meity.gov.in/content/digital-personal-data-protection-act-2023"),
    ("[6] NER Deep Learning Survey (arXiv)", "https://arxiv.org/abs/2007.15168"),
    ("[7] scrubadub library",                "https://scrubadub.readthedocs.io/"),
    ("[8] Lison et al. – Anonymisation NLP", "https://aclanthology.org/2021.bionlp-1.3/"),
]

ref_txb = s.shapes.add_textbox(Inches(0.55), Inches(6.55), Inches(12.2), Inches(0.58))
ref_txb.word_wrap = False
ref_tf = ref_txb.text_frame
ref_tf.word_wrap = False

for row_idx, row in enumerate([refs_row1, refs_row2]):
    p = ref_tf.paragraphs[0] if row_idx == 0 else ref_tf.add_paragraph()
    p.space_before = Pt(1)
    for i, (label, url) in enumerate(row):
        run = p.add_run()
        run.text = label
        run.hyperlink.address = url
        run.font.size = Pt(7.5)
        run.font.underline = True
        _force_run_color(run, "FFFFFF")  # must come after hyperlink to win over theme hlink colour
        if i < len(row) - 1:
            sep = p.add_run()
            sep.text = "   ·   "
            sep.font.size = Pt(7.5)
            sep.font.color.rgb = MUTED


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — What is PrivaTrace
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "What is PrivaTrace?",
    left_items=[
        "End-to-end PII detection and redaction platform for English and Hindi documents",
        "Supports text, structured files (CSV, JSON, Markdown), images (PNG/JPG via OCR), and PDFs",
        "Three ingestion modes: Local file upload · Pasted text · Cloud (AWS S3) auto-ingest",
        "AI-powered entity recognition via Microsoft Presidio + custom regex fallback",
        "Secure Chat: redacts your prompt before sending to an on-premise Ollama LLM, then re-identifies the response",
        "All processing is on-premise — no PII ever leaves your infrastructure",
    ],
    right_items=[
        "React 18 + Vite single-page application with a dark-mode UI",
        "FastAPI backend with async endpoints",
        "Redis for distributed coordination",
        "AWS S3 for cloud document ingestion and redacted artefact storage",
        "Docker Compose — single command to run the full stack",
        "Playwright end-to-end test suite + Python API smoke tests",
    ],
    left_title="Core Purpose",
    right_title="Tech Stack at a Glance"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — Business Features (overview)
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Business Features", "What the platform delivers to end users")


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — Feature 1: PII Detection
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Feature 1 — Intelligent PII Detection",
    left_items=[
        "Detects 20+ entity types: PERSON, EMAIL, PHONE, AADHAR, PAN, UPI ID, IFSC, BANK ACCOUNT, GSTIN, PASSPORT, VOTER ID, EMPLOYEE ID, ADDRESS, ORGANISATION …",
        "Microsoft Presidio NER engine for deep English and Hindi recognition",
        "Custom regex recognisers for India-specific identifiers (Aadhar, PAN, UPI, IFSC, GSTIN)",
        "Regex patterns cover both Devanagari and Latin numerals",
        "Overlap resolution: when two models tag the same span, the higher-confidence result wins",
        "Confidence score shown per entity — user can toggle individual items off before redacting",
    ],
    right_items=[
        "Automatic language detection — no user configuration needed",
        "Devanagari script fast-path: zero-cost, ~100% accurate",
        "langdetect library fallback for romanised or ambiguous text",
        "Mixed EN+HI documents: both Presidio models run, results merged and deduplicated",
        "Label-prefixed regex (e.g. 'Name:', 'नाम:') for structured documents",
        "JSON, CSV key extraction for schema-aware detection",
    ],
    left_title="What gets detected",
    right_title="Language intelligence"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — Feature 2: Redaction
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Feature 2 — Precision Redaction & Export",
    left_items=[
        "Token-based redaction: {PERSON}, {EMAIL}, {PHONE} — readable, auditable output",
        "Multiple entities of the same type numbered: {PERSON}, {PERSON_2}, {PERSON_3} …",
        "Custom aliases per entity: user can name a token [Client-A] instead of {PERSON}",
        "Selective redaction: user deactivates specific PII items; others remain untouched",
        "Precision replacement by character offset — no accidental double-replacement",
    ],
    right_items=[
        "Images (PNG/JPG): black-box burn-in over PII coordinates — real redacted PNG exported",
        "PDFs: convert to images, burn per page, export multi-page redacted PDF",
        "Text/CSV/JSON/MD: token replacement, exported as .txt",
        "Download button serves the genuine redacted artefact from the backend vault",
        "Cloud auto-sync: redacted file uploaded to S3 redacted/ prefix with full metadata",
    ],
    left_title="Token redaction",
    right_title="File-format redaction"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — Feature 3: Secure Chat
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Feature 3 — Secure Chat (Privacy-Preserving LLM)",
    left_items=[
        "User types a prompt containing PII",
        "Backend detects and redacts PII before the prompt leaves the app",
        "Redacted prompt forwarded to on-premise Ollama (qwen2.5:1.5b or configurable)",
        "Ollama never sees any real personal data",
        "AI response returned with token placeholders",
        "Back-end re-identifies tokens — user receives the full, natural answer",
        "Full trace shown in UI: original → redacted → raw AI → re-identified",
    ],
    right_items=[
        "Multiple entities of the same type correctly round-trip: {PERSON} ≠ {PERSON_2}",
        "Token-to-original map rebuilt from character offsets, not string matching",
        "Longer tokens replaced first — prevents prefix-match collisions",
        "Redis stores token map with 30-minute TTL for session durability",
        "Entire chain runs on-premise — LLM never connects to external APIs",
        "Configurable model via OLLAMA_MODEL environment variable",
    ],
    left_title="Pipeline",
    right_title="Correctness & privacy guarantees"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — Feature 4: Cloud Ingest
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Feature 4 — Cloud Document Ingest (AWS S3)",
    left_items=[
        "Two ingest paths: real-time Lambda webhook + polling S3 Sentinel background worker",
        "S3 Sentinel polls uploads/ prefix every 8 seconds",
        "On new file: auto-download → OCR/extract → detect language → analyze PII",
        "Processed files surface immediately in the Cloud Forge dashboard tab",
        "User reviews, selects entities, finalises redaction — one click",
        "Redacted artefact auto-uploaded to S3 redacted/ prefix",
    ],
    right_items=[
        "Bidirectional S3 metadata link: original ↔ redacted file",
        "Original file tagged: detected-language, pii-entity-count, redacted-key",
        "Redacted file tagged: source-key, source-filename, detected-language",
        "Any downstream service can traverse the pair from metadata alone — no database",
        "Idempotency: detected-language presence = already processed; skip",
        "Restart-safe: metadata survives server restarts",
    ],
    left_title="Ingest flow",
    right_title="S3 metadata design"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — NFR section header
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Non-Functional Requirements",
               "Reliability · Correctness · Scalability · Observability")


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — NFR: Language Detection
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "NFR — Automatic Language Detection", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

cards = [
    ("Tier 1 — Devanagari Fast-Path",
     ["Regex scan for Unicode block U+0900–U+097F",
      "Any Devanagari char → 'hi' in ~0 µs",
      "Script-exclusive: ~100% accurate, zero network cost",
      "Handles Hindi, Marathi, Nepali"],
     ACCENT),
    ("Tier 2 — langdetect Fallback",
     ["Google's language-ID library (offline)",
      "Used when no Devanagari present",
      "All Indic ISO codes mapped to 'hi'",
      "Everything else defaults to 'en'",
      "~1 ms per call"],
     ACCENT2),
    ("Mixed Document Handling",
     ["Devanagari + Latin → ['en', 'hi']",
      "Both Presidio models run in sequence",
      "Results merged; overlapping spans",
      "resolved by confidence score",
      "Verified by automated test suite"],
     GREEN),
]
card_row(s, cards, y=2.0, card_h=4.8)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — NFR: De-duplication
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "NFR — Idempotent Processing & De-duplication", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

cards = [
    ("Layer 1\nIn-Memory Set",
     ["processed_keys set on CloudRegistry singleton",
      "O(1) lookup — zero network cost",
      "Scoped to process lifetime",
      "Warms on restart from S3 metadata",
      "Role: performance fast-path"],
     ACCENT),
    ("Layer 2\nRedis SET NX EX",
     ["Atomic claim: SET key 1 NX EX 300",
      "Only ONE node wins per S3 key",
      "Prevents parallel sentinel nodes racing",
      "TTL = 5 min auto-releases on crash",
      "Falls back gracefully if Redis is down"],
     ACCENT2),
    ("Layer 3\nS3 Object Metadata",
     ["detected-language written after analysis",
      "Survives server restarts (durable)",
      "head_object check before processing",
      "No DB required — S3 is the source of truth",
      "Role: restart-safe idempotency"],
     GREEN),
]
card_row(s, cards, y=2.0, card_h=4.8)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — NFR: Re-identification Correctness
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "NFR — Re-identification Correctness",
    left_items=[
        "Numbered tokens {PERSON}, {PERSON_2}, {PERSON_3} … survive the full round-trip",
        "Token map rebuilt from character offsets (start/end) — not naive string matching",
        "Same counting logic replicated between redact and reidentify methods",
        "Longer tokens always replaced first — prevents {PERSON} being a false prefix of {PERSON_2}",
        "Tested: mixed EN+HI doc with two distinct named persons correctly restored",
    ],
    right_items=[
        "Old bug: regex \\{PERSON_\\d+\\} collapsed ALL numbered tokens to the same person",
        "Fix: explicit token → original dict, built deterministically per entity_counts",
        "Alias support: [Client-A] style tokens also round-trip correctly",
        "Inactive PII items excluded from both redaction and re-identification",
        "All cases covered by automated test in scripts/test_lang_detect.py",
    ],
    left_title="Current design",
    right_title="Previous bug & fix"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 13 — NFR: Resilience
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "NFR — Resilience & Graceful Degradation",
    left_items=[
        "Presidio AI engine: lazy-loaded; if spaCy model unavailable, falls back to pure regex mode — service keeps running",
        "Redis unavailable: sentinel falls back to single-node mode automatically",
        "S3 connectivity lost: head_object / copy_object errors caught and logged; processing continues",
        "Image OCR fails: exception caught, text redaction written to fallback .txt file",
        "PDF conversion fails: same text-fallback path",
        "Ollama offline: chat endpoint returns HTTP 500 with clear error, frontend shows user-facing message",
    ],
    right_items=[
        "All external I/O wrapped in try/except — no uncaught exceptions crash the server",
        "S3 Sentinel runs in daemon thread — never blocks FastAPI startup",
        "Temp vault cleared on startup — prevents stale file leaks across restarts",
        "Background sentinel error loop: logs error, continues polling — never exits",
        "Docker health-checks defined for backend, Redis, and Ollama containers",
    ],
    left_title="Failure modes handled",
    right_title="Operational safety"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 14 — Architecture Overview
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
section_header(s, "Architecture", "System design and data flow")


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 15 — Architecture Diagram (text-based)
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "Architecture Overview", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

# Row 1: User layer
add_rect(s, 0.4, 1.7, 12.5, 0.35, fill=RGBColor(0x06, 0x10, 0x20))
add_text(s, "USER LAYER", 0.5, 1.72, 3, 0.3, size=10, bold=True, color=MUTED)
add_rect(s, 2.0, 1.72, 2.8, 0.28, fill=RGBColor(0x0A, 0x25, 0x40), line=ACCENT)
add_text(s, "Browser  (React 18 + Vite :3000)", 2.05, 1.74, 2.7, 0.24, size=10, color=ACCENT)

# arrows down
add_text(s, "↕  REST / JSON", 3.05, 2.1, 2.2, 0.3, size=10, color=MUTED, italic=True)
add_text(s, "↓  POST /api/s3/webhook", 8.6, 2.1, 2.8, 0.3, size=10, color=MUTED, italic=True)

# Row 2: FastAPI
add_rect(s, 0.4, 2.45, 12.5, 0.35, fill=RGBColor(0x06, 0x10, 0x20))
add_text(s, "API LAYER", 0.5, 2.47, 3, 0.3, size=10, bold=True, color=MUTED)
add_rect(s, 1.6, 2.47, 9.8, 0.28, fill=RGBColor(0x0D, 0x22, 0x38), line=ACCENT2)
add_text(s, "FastAPI Backend  :8001   /api/analyze  · /api/redact  · /api/chat  · /api/download  · /api/s3/*", 1.65, 2.49, 9.6, 0.24, size=10, color=WHITE)

# Row 3: Services
add_rect(s, 0.4, 2.9, 12.5, 1.05, fill=RGBColor(0x04, 0x0D, 0x18))
add_text(s, "SERVICE LAYER", 0.5, 2.92, 3, 0.3, size=10, bold=True, color=MUTED)

svc_boxes = [
    ("ExtractionService", "MarkItDown\nPillow OCR\npytesseract\neng+hin", ACCENT),
    ("RedactionService", "Presidio EN+HI\nCustom Regex\nToken map\nRe-identify", ACCENT2),
    ("StorageService", "boto3 / S3\nUpload+Download\nMetadata write\nList objects", GREEN),
    ("OllamaTraceService", "Redis token cache\nOllama REST\nRe-identify\nChat pipeline", YELLOW),
]
sw = 2.6
for i, (name, detail, col) in enumerate(svc_boxes):
    x = 0.6 + i * (sw + 0.22)
    add_rect(s, x, 2.98, sw, 0.88, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_text(s, name, x + 0.08, 3.0, sw - 0.16, 0.28, size=11, bold=True, color=col)
    add_text(s, detail, x + 0.08, 3.3, sw - 0.16, 0.55, size=9, color=MUTED)

# Row 4: Infrastructure
add_rect(s, 0.4, 4.05, 12.5, 0.35, fill=RGBColor(0x06, 0x10, 0x20))
add_text(s, "INFRASTRUCTURE", 0.5, 4.07, 3, 0.3, size=10, bold=True, color=MUTED)

infra = [
    ("Redis :6379", "Token TTL\nSentinel claims", ACCENT),
    ("Ollama :11434", "qwen2.5:1.5b\nOn-premise LLM", ACCENT2),
    ("AWS S3", "uploads/\nredacted/\nObject metadata", GREEN),
    ("S3 Sentinel\n(daemon thread)", "Poll 8 s\n3-layer dedup\nAuto-analyze", YELLOW),
    ("Temp Vault\n(local disk)", "File staging\nCleared on start", MUTED),
]
iw = 2.2
for i, (name, detail, col) in enumerate(infra):
    x = 0.5 + i * (iw + 0.26)
    add_rect(s, x, 4.13, iw, 0.9, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_text(s, name, x + 0.08, 4.15, iw - 0.16, 0.34, size=10, bold=True, color=col)
    add_text(s, detail, x + 0.08, 4.5, iw - 0.16, 0.5, size=9, color=MUTED)

# Row 5: Containers
add_rect(s, 0.4, 5.12, 12.5, 0.28, fill=RGBColor(0x06, 0x10, 0x20))
add_text(s, "CONTAINERS (Docker Compose)", 0.5, 5.14, 5, 0.24, size=10, bold=True, color=MUTED)
add_text(s, "backend  ·  frontend  ·  redis  ·  ollama   — single  docker-compose up", 4.0, 5.14, 9.0, 0.24, size=11, color=LIGHT)

# Row 6: Testing
add_rect(s, 0.4, 5.48, 12.5, 0.28, fill=RGBColor(0x04, 0x0A, 0x12))
add_text(s, "TESTING", 0.5, 5.5, 3, 0.24, size=10, bold=True, color=MUTED)
add_text(s, "Playwright E2E (6 tests)   ·   Python API smoke suite (15 cases, EN+HI)   ·   scripts/test_lang_detect.py", 2.5, 5.5, 10.4, 0.24, size=11, color=LIGHT)

# Legend
add_text(s, "Legend:", 0.5, 5.9, 1.3, 0.28, size=10, bold=True, color=MUTED)
for i, (label, col) in enumerate([("Frontend/External", ACCENT), ("Core Services", ACCENT2), ("Storage/Cloud", GREEN), ("AI/LLM", YELLOW)]):
    x = 1.6 + i * 2.7
    add_rect(s, x, 5.94, 0.28, 0.18, fill=col)
    add_text(s, label, x + 0.34, 5.9, 2.2, 0.28, size=10, color=MUTED)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 16 — Data Flow: File Redaction
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "Data Flow — Local File Redaction", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

steps = [
    ("1", "Upload", "User uploads file via Browser UI\n(PNG/JPG/PDF/TXT/CSV/JSON/MD)", ACCENT),
    ("2", "Extract", "ExtractionService: OCR (eng+hin)\nor text parse → text + word coords", ACCENT),
    ("3", "Detect Language", "RedactionService.detect_language()\nDevanagari regex → langdetect fallback", ACCENT2),
    ("4", "Analyze PII", "Presidio EN + HI (if mixed)\nCustom regex patterns\nOverlap deduplication", ACCENT2),
    ("5", "Review", "Frontend shows PII map\nUser toggles entities, sets aliases", GREEN),
    ("6", "Redact", "Image: PIL black-box burn-in\nPDF: per-page burn → save as PDF\nText: token replacement", GREEN),
    ("7", "Export / Sync", "Download redacted artefact\nS3 upload with bidirectional metadata", YELLOW),
]

sw2 = 1.58
gap2 = 0.06
y2 = 2.0
for i, (num, title, detail, col) in enumerate(steps):
    x = 0.32 + i * (sw2 + gap2)
    add_rect(s, x, y2, sw2, 4.8, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_rect(s, x, y2, sw2, 0.08, fill=col)
    add_text(s, num, x + 0.06, y2 + 0.1, 0.4, 0.4, size=20, bold=True, color=col)
    add_text(s, title, x + 0.06, y2 + 0.55, sw2 - 0.12, 0.4, size=12, bold=True, color=WHITE)
    add_text(s, detail, x + 0.06, y2 + 1.0, sw2 - 0.12, 3.6, size=10.5, color=LIGHT, wrap=True)
    if i < len(steps) - 1:
        add_text(s, "→", x + sw2 - 0.03, y2 + 2.1, 0.2, 0.4, size=16, bold=True, color=MUTED)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 17 — Data Flow: Cloud Ingest
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Data Flow — Cloud Ingest (S3 Sentinel)",
    left_items=[
        "S3 Sentinel daemon polls uploads/ every 8 seconds",
        "For each new key: check in-memory set → Redis SET NX EX claim → S3 head_object metadata guard",
        "Download file to local temp_vault",
        "OCR / extract text → detect language → Presidio + custom recognisers",
        "Write detected-language, pii-entity-count, redacted-key:'', to S3 object metadata",
        "Add to Cloud Forge in-memory registry → release Redis claim",
        "User reviews in Cloud Forge tab, finalises redaction, downloads or auto-syncs to S3",
        "On finalise: update original S3 object metadata with redacted-key path",
    ],
    right_items=[
        "Deduplication guarantee: if detected-language metadata present → skip (3-layer)",
        "Bidirectional metadata: original knows its redacted copy, redacted knows its source",
        "Parallel-safe: Redis SET NX EX ensures exactly-one processing across multiple nodes",
        "Crash-safe: Redis TTL auto-expires claim after 5 min → eligible for retry",
        "Webhook path: AWS Lambda posts to /api/s3/webhook for real-time push (no polling delay)",
        "Registry queue persists in memory for UI; S3 metadata persists durably",
    ],
    left_title="Processing steps",
    right_title="Guarantees"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 18 — S3 Metadata Design
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "S3 Metadata Design — Bidirectional Linking", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

# Original object box
add_rect(s, 0.5, 1.8, 5.6, 4.8, fill=RGBColor(0x0A, 0x17, 0x2A), line=ACCENT)
add_rect(s, 0.5, 1.8, 5.6, 0.08, fill=ACCENT)
add_text(s, "uploads/invoice.pdf  (original)", 0.65, 1.88, 5.3, 0.4, size=13, bold=True, color=ACCENT)
rows_l = [
    ("detected-language", '"en,hi"', "Set by: S3 Sentinel after analysis"),
    ("pii-entity-count",  '"7"',     "Set by: S3 Sentinel after analysis"),
    ("redacted-key",      '""  →  "redacted/…"', "Empty on analysis; filled on finalise"),
]
y_r = 2.4
for key, val, note in rows_l:
    add_rect(s, 0.65, y_r, 5.2, 0.55, fill=RGBColor(0x06, 0x10, 0x20))
    add_text(s, key, 0.75, y_r + 0.04, 2.2, 0.25, size=11, bold=True, color=ACCENT)
    add_text(s, val, 2.9, y_r + 0.04, 2.3, 0.25, size=11, color=GREEN)
    add_text(s, note, 0.75, y_r + 0.28, 4.9, 0.22, size=9, color=MUTED, italic=True)
    y_r += 0.65
add_text(s, "Processed guard: if detected-language\nis present → skip on next poll", 0.65, y_r + 0.1, 5.2, 0.6, size=10, color=YELLOW)

# Arrow
add_text(s, "↔", 6.3, 3.8, 0.9, 0.6, size=32, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
add_text(s, "bidirectional\nlink", 6.2, 4.45, 1.0, 0.4, size=9, color=MUTED, align=PP_ALIGN.CENTER, italic=True)

# Redacted object box
add_rect(s, 7.2, 1.8, 5.6, 4.8, fill=RGBColor(0x0A, 0x17, 0x2A), line=ACCENT2)
add_rect(s, 7.2, 1.8, 5.6, 0.08, fill=ACCENT2)
add_text(s, "redacted/redacted_invoice.pdf", 7.35, 1.88, 5.3, 0.4, size=13, bold=True, color=ACCENT2)
rows_r = [
    ("detected-language", '"en,hi"',               "Copied from analysis result"),
    ("pii-entity-count",  '"7"',                   "Copied from analysis result"),
    ("source-filename",   '"invoice.pdf"',          "Set by: redact endpoint"),
    ("source-key",        '"uploads/invoice.pdf"',  "Set by: redact endpoint"),
]
y_r2 = 2.4
for key, val, note in rows_r:
    add_rect(s, 7.35, y_r2, 5.2, 0.55, fill=RGBColor(0x06, 0x10, 0x20))
    add_text(s, key, 7.45, y_r2 + 0.04, 2.2, 0.25, size=11, bold=True, color=ACCENT2)
    add_text(s, val, 9.6, y_r2 + 0.04, 2.8, 0.25, size=11, color=GREEN)
    add_text(s, note, 7.45, y_r2 + 0.28, 4.9, 0.22, size=9, color=MUTED, italic=True)
    y_r2 += 0.65


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 19 — Testing Strategy
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Testing Strategy",
    left_items=[
        "Python API smoke suite — 15 cases covering EN + HI × text / image / PDF / CSV / JSON / Markdown",
        "Base64-encoded fixtures in tests/fixtures/ for reproducible binary file tests",
        "Playwright E2E suite — 6 live-backend UI tests (navigation, EN text, HI text, file upload, image OCR + download, chat)",
        "Image download test asserts PNG magic bytes (\\x89PNG) — verifies real visual redaction, not a masquerading text file",
        "Chat test gated by PRIVATRACE_RUN_CHAT_E2E=1 env flag (requires Ollama running)",
        "scripts/test_lang_detect.py — unit-level tests for language detection and re-identification round-trip",
        "scripts/all-test.bat — single command runs all three suites in order",
    ],
    right_items=[
        "scripts/run_regression_batch.py — batch regression across all fixture payloads",
        "Test results written to scripts/debug_outputs/ for inspection",
        "CI-ready: all suites exit non-zero on failure",
        "Playwright artifacts (screenshots, traces) saved to frontend/playwright-report/",
        "TESTING.md — single test guide documenting all suites, flags, and fixture format",
    ],
    left_title="Test suites",
    right_title="Tooling & CI"
)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 20 — Summary / Closing
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.08, fill=ACCENT)
add_rect(s, 0, 7.42, 13.33, 0.08, fill=ACCENT2)

add_text(s, "PrivaTrace — Summary", 0.5, 0.7, 12.3, 0.8,
         size=32, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_rect(s, 4.5, 1.55, 4.33, 0.06, fill=ACCENT2)

cards_final = [
    ("Business Value",
     ["EN + HI PII detection out of the box",
      "Real visual redaction for images & PDFs",
      "Privacy-preserving on-premise LLM chat",
      "Zero-click cloud document ingest",
      "Auditable token-based redaction output"],
     ACCENT),
    ("Non-Functional",
     ["3-layer deduplication (memory → Redis → S3)",
      "Exactly-once processing across parallel nodes",
      "Restart-safe via S3 object metadata",
      "Graceful degradation on every external dependency",
      "Correct re-identification for all entity types"],
     ACCENT2),
    ("Architecture",
     ["FastAPI · React 18 · Docker Compose",
      "Presidio · langdetect · pytesseract",
      "Redis · AWS S3 · Ollama (on-premise)",
      "Playwright E2E + Python API smoke tests",
      "Bidirectional S3 metadata linking"],
     GREEN),
]
card_row(s, cards_final, y=1.8, card_h=4.8)

add_text(s, "github.com/Jhalakk12/PrivaTrace",
         0.5, 6.6, 12.3, 0.4, size=13, color=MUTED, align=PP_ALIGN.CENTER, italic=True)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 21 — References & Technologies
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "References & Technologies",
    left_items=[
        "PII — Personally Identifiable Information: any data that can uniquely identify a living individual",
        "NER — Named Entity Recognition: ML classification of text spans into entity types (PERSON, ORG, LOCATION …)",
        "Devanagari Unicode Block (U+0900–U+097F): script code-point range used to fast-detect Hindi/Marathi/Nepali without a model",
        "TOCTOU — Time-of-Check-Time-of-Use race condition: state changes between the safety check and the action in concurrent systems",
        "Redis SET NX EX — atomic conditional set: standard distributed-lock primitive (NX = write only if absent, EX = auto-expire TTL)",
        "S3 Object Metadata: arbitrary key-value pairs stored alongside S3 objects, queryable via HeadObject without downloading the file",
        "Token-based redaction: reversible PII masking with typed placeholders ({PERSON}, {EMAIL} …) that preserve document structure",
        "OCR — Optical Character Recognition: extraction of machine-readable text from raster images or scanned PDFs",
    ],
    right_items=[
        "FastAPI — async Python REST framework (Starlette + Pydantic); auto-generated OpenAPI docs",
        "Microsoft Presidio Analyzer — open-source PII detection engine; supports custom regex and ML recognisers",
        "spaCy en_core_web_sm — lightweight English NLP pipeline used by Presidio for NER (~12 MB model)",
        "pytesseract + Tesseract OCR — image text extraction; eng+hin language packs for bilingual documents",
        "langdetect — language identification library (port of Google's language-detection, runs fully offline)",
        "pdf2image + Pillow — Poppler-based PDF-to-image rendering and PIL image manipulation / visual burn-in",
        "Redis — in-memory data store: 30-min token cache for re-identification + distributed sentinel lock (SET NX EX)",
        "boto3 / AWS S3 — official AWS SDK; MetadataDirective=REPLACE for non-destructive S3 metadata updates",
        "React 18 + Vite — SPA frontend; Playwright for cross-browser E2E automation; Docker Compose for orchestration",
    ],
    left_title="Concepts",
    right_title="Technologies"
)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 22 — Future Roadmap
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
content_slide(s, "Future Roadmap — What Else Can Be Done?",
    left_items=[
        "Additional Indian languages — Tamil, Telugu, Bengali, Marathi via dedicated spaCy models and Presidio analysers",
        "DPDP Act & GDPR compliance reports — machine-readable audit log: what was redacted, when, and by whom",
        "Role-based access control — viewer / reviewer / approver roles; supervisory sign-off before finalising redaction",
        "Immutable audit trail — cryptographically signed redaction log written to append-only S3 or a blockchain anchor",
        "Database-backed PII registry — replace in-memory registry with PostgreSQL for multi-instance sharing and restart persistence",
        "Re-extraction of redacted PDFs — post-burn OCR pass to produce searchable text from visually redacted documents",
        "Confidence threshold UI control — let users filter detections by minimum confidence score before committing to redaction",
        "Full AWS deployment — containerise backend on ECS Fargate, frontend on CloudFront + S3, secrets in Secrets Manager, infra as code via Terraform/CDK",
    ],
    right_items=[
        "Real-time collaborative review — multi-user concurrent annotation with WebSocket live sync and conflict resolution",
        "Mobile / browser-extension client — on-the-go document scanning and redaction without the full web app",
        "Webhook notification framework — push alerts to Slack, email, or HTTP endpoints when a redaction completes",
        "Auto-scheduled S3 scans — configurable cron expression for recurring prefix scans beyond the polling sentinel",
        "Plugin system for custom recognisers — tenant-uploadable YAML/regex packs for domain-specific IDs (contract numbers, employee codes)",
        "Redaction policy templates — save and reuse entity selection, alias names, and confidence thresholds across document batches",
        "LLM model switcher — UI toggle between on-premise Ollama models and API-compatible cloud LLMs (with user consent)",
        "Migrate S3 Sentinel → Lambda + SQS — S3 event notification → SQS queue → Lambda consumer: extract, detect, redact, write back to S3; eliminates polling, scales to zero, exactly-once via SQS deduplication ID",
    ],
    left_title="Data, compliance, quality & cloud",
    right_title="UX, integration & serverless migration"
)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 23 — AWS Serverless Migration Architecture
# ══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
full_bg(s)
add_rect(s, 0, 0, 13.33, 0.72, fill=RGBColor(0x06, 0x08, 0x0E))
add_text(s, "PrivaTrace", 0.3, 0.12, 4, 0.5, size=16, bold=True, color=ACCENT)
add_text(s, "Future — AWS Serverless Migration  (Lambda + SQS)", 0.5, 0.88, 12.3, 0.6,
         size=26, bold=True, color=WHITE)
accent_bar(s, y=1.52)

# ── Current vs Target side-by-side ───────────────────────────────────────────
add_text(s, "Current Architecture", 0.55, 1.65, 5.9, 0.35,
         size=13, bold=True, color=MUTED)
add_text(s, "Target Serverless Architecture", 6.9, 1.65, 6.0, 0.35,
         size=13, bold=True, color=ACCENT)
add_rect(s, 6.66, 1.62, 0.02, 5.5, fill=RGBColor(0x22, 0x2E, 0x40))

# Current flow boxes
cur_steps = [
    ("S3 uploads/", "File lands in bucket", MUTED),
    ("S3 Sentinel\n(daemon thread)", "Poll every 8 s\nRedis NX lock\nhead_object guard", YELLOW),
    ("FastAPI Backend", "Download → OCR\nDetect lang → Presidio\nWrite S3 metadata", ACCENT2),
    ("S3 redacted/", "Redacted file saved\nbidirectional metadata", GREEN),
]
y_c = 2.1
for title, detail, col in cur_steps:
    add_rect(s, 0.55, y_c, 5.6, 0.88, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_rect(s, 0.55, y_c, 5.6, 0.07, fill=col)
    add_text(s, title,  0.7, y_c + 0.1,  5.3, 0.3,  size=11, bold=True, color=col)
    add_text(s, detail, 0.7, y_c + 0.42, 5.3, 0.42, size=9.5, color=MUTED, italic=True)
    if y_c < 4.5:
        add_text(s, "↓", 3.1, y_c + 0.93, 0.3, 0.22, size=13, bold=True, color=MUTED,
                 align=PP_ALIGN.CENTER)
    y_c += 1.12

add_text(s, "Limitation: always-on thread; single-node bottleneck;\npolling delay up to 8 s; manual scaling",
         0.55, y_c, 5.6, 0.5, size=9.5, color=RED, italic=True)

# Target flow boxes
tgt_steps = [
    ("S3 uploads/\n(S3 Event Notification)", "PutObject triggers\nS3 → SQS message", ACCENT),
    ("Amazon SQS\n(Standard Queue + DLQ)", "MessageDeduplicationId = S3 key\nVisibility timeout = 5 min\nDead-letter queue for failures", ACCENT2),
    ("AWS Lambda\n(PrivaTrace-Redact)", "Download from S3 → OCR\nDetect lang → Presidio\nBurn-in redaction\nWrite redacted/ + metadata", GREEN),
    ("S3 redacted/\n+ CloudWatch Logs", "Redacted file saved\nBidirectional metadata\nFull invocation audit trail", ACCENT),
]
y_t = 2.1
for title, detail, col in tgt_steps:
    add_rect(s, 6.9, y_t, 6.0, 0.88, fill=RGBColor(0x0A, 0x17, 0x2A), line=col)
    add_rect(s, 6.9, y_t, 6.0, 0.07, fill=col)
    add_text(s, title,  7.05, y_t + 0.1,  5.7, 0.3,  size=11, bold=True, color=col)
    add_text(s, detail, 7.05, y_t + 0.42, 5.7, 0.42, size=9.5, color=MUTED, italic=True)
    if y_t < 4.5:
        add_text(s, "↓", 9.8, y_t + 0.93, 0.3, 0.22, size=13, bold=True, color=MUTED,
                 align=PP_ALIGN.CENTER)
    y_t += 1.12

add_text(s, "Benefits: event-driven (zero polling); scales to zero; pay-per-invocation;\nSQS dedup = exactly-once; DLQ catches failures; fully managed",
         6.9, y_t, 6.0, 0.5, size=9.5, color=GREEN, italic=True)

# ── Stamp logo footer on every slide ─────────────────────────────────────────
for slide in prs.slides:
    add_logo(slide)

# ── Override theme hlink colour → white (prevents PowerPoint from applying
#    the theme cyan/blue on every hyperlink run regardless of rPr solidFill) ──
_THEME_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme'
_A_NS      = 'http://schemas.openxmlformats.org/drawingml/2006/main'
for _rel in prs.slide_masters[0].part.rels.values():
    if _rel.reltype == _THEME_REL:
        _tp = _rel.target_part
        if hasattr(_tp, '_element'):
            _theme_tree = _tp._element
            _modify_blob = False
        else:
            _theme_tree = _etree.fromstring(_tp.blob)
            _modify_blob = True
        for _hlink_el in _theme_tree.findall(f'.//{{{_A_NS}}}hlink'):
            for _child in list(_hlink_el):
                _hlink_el.remove(_child)
            _srgb = _etree.SubElement(_hlink_el, _qn('a:srgbClr'))
            _srgb.set('val', 'FFFFFF')
        if _modify_blob:
            _tp._blob = _etree.tostring(_theme_tree, xml_declaration=True,
                                        encoding='UTF-8', standalone=True)
        break

# ── Save ──────────────────────────────────────────────────────────────────────
prs.save(OUT_PATH)
print(f"Saved: {OUT_PATH}")
