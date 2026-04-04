from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerResult
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from typing import List, Dict, Any, Optional
import re
from logger import get_logger

log = get_logger(__name__)

# Use en_core_web_sm explicitly — avoids Presidio auto-downloading en_core_web_lg at runtime
_NLP_CONFIGURATION = {
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
}

# RECOVERY INITIALIZER
# This prevents the 'Exit Code 1' startup crash in environments without SpaCy models
_analyzer = None
_anonymizer = None
_custom_recognizers = None

def get_analyzer():
    global _analyzer
    if _analyzer is None:
        try:
            # Attempt AI Load with explicit sm model config
            provider = NlpEngineProvider(nlp_configuration=_NLP_CONFIGURATION)
            _analyzer = AnalyzerEngine(nlp_engine=provider.create_engine())
        except Exception as e:
            log.error("nlp_engine_load_failed", extra={"event_action": "nlp_engine_init", "event_outcome": "failure"}, exc_info=True)
            # Safety Fallback
            _analyzer = None 
    return _analyzer


def get_custom_recognizers():
    global _custom_recognizers
    if _custom_recognizers is None:
        digit_class = f"0-9{RedactionService.DEVANAGARI_DIGITS}"
        recognizer_definitions = [
            {
                "entity": "UPI_ID",
                "patterns": [
                    Pattern(
                        name="upi_id_pattern",
                        regex=r"\b[a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,}[a-zA-Z0-9]{0,}\b",
                        score=0.92,
                    ),
                ],
            },
            {
                "entity": "IFSC_CODE",
                "patterns": [
                    Pattern(
                        name="ifsc_code_pattern",
                        regex=r"\b[A-Z]{4}0[A-Z0-9]{6}\b",
                        score=0.96,
                    ),
                ],
            },
            {
                "entity": "BANK_ACCOUNT",
                "patterns": [
                    Pattern(
                        name="bank_account_en_pattern",
                        regex=rf"(?im)(?:(?<=account number: )|(?<=account number:)|(?<=bank account: )|(?<=bank account:)|(?<=acct no: )|(?<=acct no:))[{digit_class}]{{9,18}}\b",
                        score=0.94,
                    ),
                    Pattern(
                        name="bank_account_hi_pattern",
                        regex=rf"(?im)(?:(?<=खाता संख्या: )|(?<=खाता संख्या:)|(?<=बैंक खाता: )|(?<=बैंक खाता:)|(?<=खाता नंबर: )|(?<=खाता नंबर:))[{digit_class}]{{9,18}}\b",
                        score=0.94,
                    ),
                ],
            },
            {
                "entity": "PIN_CODE",
                "patterns": [
                    Pattern(
                        name="pin_code_en_pattern",
                        regex=rf"(?im)(?:(?<=pin code: )|(?<=pin code:)|(?<=postal code: )|(?<=postal code:)|(?<=zip code: )|(?<=zip code:))[{digit_class}]{{6}}\b",
                        score=0.92,
                    ),
                    Pattern(
                        name="pin_code_hi_pattern",
                        regex=rf"(?im)(?:(?<=पिन कोड: )|(?<=पिन कोड:)|(?<=डाक कोड: )|(?<=डाक कोड:)|(?<=पोस्टल कोड: )|(?<=पोस्टल कोड:))[{digit_class}]{{6}}\b",
                        score=0.92,
                    ),
                ],
            },
            {
                "entity": "VOTER_ID",
                "patterns": [
                    Pattern(
                        name="voter_id_generic_pattern",
                        regex=r"\b[A-Z]{3}[0-9]{7}\b",
                        score=0.93,
                    ),
                ],
            },
            {
                "entity": "CREDIT_CARD",
                "patterns": [
                    Pattern(
                        name="credit_card_pattern",
                        regex=rf"(?im)(?:(?<=credit card: )|(?<=credit card:)|(?<=क्रेडिट कार्ड: )|(?<=क्रेडिट कार्ड:))[{digit_class}][{digit_class}\s-]{{14,22}}\b",
                        score=0.95,
                    ),
                ],
            },
            {
                "entity": "DEBIT_CARD",
                "patterns": [
                    Pattern(
                        name="debit_card_pattern",
                        regex=rf"(?im)(?:(?<=debit card: )|(?<=debit card:)|(?<=डेबिट कार्ड: )|(?<=डेबिट कार्ड:))[{digit_class}][{digit_class}\s-]{{14,22}}\b",
                        score=0.95,
                    ),
                ],
            },
            {
                "entity": "PASSPORT_NUMBER",
                "patterns": [
                    Pattern(
                        name="passport_number_pattern",
                        regex=r"\b[A-PR-WY][0-9]{7}\b",
                        score=0.95,
                    ),
                ],
            },
            {
                "entity": "DRIVING_LICENSE",
                "patterns": [
                    Pattern(
                        name="driving_license_pattern",
                        regex=r"\b[A-Z]{2}[0-9]{2}[0-9]{11}\b",
                        score=0.95,
                    ),
                ],
            },
            {
                "entity": "GSTIN",
                "patterns": [
                    Pattern(
                        name="gstin_pattern",
                        regex=r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][A-Z0-9]Z[A-Z0-9]\b",
                        score=0.97,
                    ),
                ],
            },
        ]

        _custom_recognizers = []
        for definition in recognizer_definitions:
            for language in ("en", "hi"):
                recognizer = PatternRecognizer(
                    supported_entity=definition["entity"],
                    patterns=definition["patterns"],
                    supported_language=language,
                    name=f"{definition['entity']}_{language}_recognizer",
                )
                _custom_recognizers.append((definition["entity"], language, recognizer))

    return _custom_recognizers

class RedactionService:
    DEVANAGARI_DIGITS = "०-९"
    DEVANAGARI_CHARS = "\u0900-\u097F"
    OCR_SPACE_CHARS = "\s\u00A0\u200c\u200d"
    ENTITY_PRIORITY = {
        "EMAIL_ADDRESS": 100,
        "EMAIL": 100,
        "PHONE_NUMBER": 95,
        "PHONE": 95,
        "AADHAR_NUMBER": 95,
        "PAN_NUMBER": 95,
        "EMPLOYEE_ID": 95,
        "UPI_ID": 95,
        "IFSC_CODE": 95,
        "BANK_ACCOUNT": 95,
        "VOTER_ID": 95,
        "CREDIT_CARD": 95,
        "DEBIT_CARD": 96,
        "PASSPORT_NUMBER": 95,
        "DRIVING_LICENSE": 95,
        "GSTIN": 95,
        "PIN_CODE": 92,
        "ADDRESS": 90,
        "PERSON": 90,
        "LOCATION": 80,
        "ORGANIZATION": 80,
        "URL": 10,
        "UK_NHS": 10,
    }

    # Devanagari Unicode block covers all Hindi / Marathi / Nepali script characters.
    _DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
    # Latin letters (English / romanised content)
    _LATIN_RE = re.compile(r"[A-Za-z]")

    @staticmethod
    def detect_language(text: str) -> List[str]:
        """
        Detect which languages are present in `text`.
        Returns a list — ['en'], ['hi'], or ['en', 'hi'] for mixed content.

        Strategy:
        1. Devanagari present → 'hi' is one of the languages (script-exclusive, ~100% reliable).
        2. Latin characters present alongside Devanagari → add 'en' (mixed document).
        3. No Devanagari → use langdetect; map any Indic code to 'hi', else 'en'.
        """
        has_devanagari = bool(RedactionService._DEVANAGARI_RE.search(text))
        has_latin = bool(RedactionService._LATIN_RE.search(text))

        if has_devanagari and has_latin:
            return ["en", "hi"]
        if has_devanagari:
            return ["hi"]

        try:
            from langdetect import detect
            detected = detect(text)
            INDIC = {"hi", "mr", "ne", "pa", "gu", "bn", "kn", "te", "ta", "ml", "si", "ur"}
            return ["hi"] if detected in INDIC else ["en"]
        except Exception:
            return ["en"]

    @staticmethod
    def analyze_text(text: str, language: str = "auto") -> List[Any]:
        """
        Run Resilient Analysis: AI + Enterprise Patterns.

        Pass language="auto" (default) to auto-detect from the text content.
        Mixed documents (Devanagari + Latin) are analysed with both 'en' and
        'hi' models and the results are merged.
        Pass language="en" or language="hi" to force a specific language.
        """
        if language == "auto":
            languages = RedactionService.detect_language(text)
        else:
            languages = [language]

        analyzer = get_analyzer()
        results = []

        for lang in languages:
            # 1. AI Scan (If Online)
            if analyzer:
                try:
                    results.extend(analyzer.analyze(text=text, language=lang))
                except Exception:
                    pass

            # 1b. Custom Presidio recognizers for structured financial and identity data.
            for entity_type, recognizer_language, recognizer in get_custom_recognizers():
                if recognizer_language != lang:
                    continue
                try:
                    results.extend(recognizer.analyze(text=text, entities=[entity_type], nlp_artifacts=None))
                except Exception:
                    pass

        # Deduplicate: for overlapping spans keep the higher-scoring result.
        results.sort(key=lambda r: (r.start, -r.score))
        deduped: List[Any] = []
        for r in results:
            if deduped and r.start < deduped[-1].end:
                if r.score > deduped[-1].score:
                    deduped[-1] = r
            else:
                deduped.append(r)
        results = deduped
        
        # 2. GUARANTEED ENTERPRISE PATTERNS (Always works even without AI)
        digit_class = f"0-9{RedactionService.DEVANAGARI_DIGITS}"
        separator = r"[:：\-–]"
        optional_space = f"[{RedactionService.OCR_SPACE_CHARS}]*"
        email_pattern = (
            r"[a-zA-Z0-9_.+-]+"
            + optional_space
            + r"@"
            + optional_space
            + r"[a-zA-Z0-9-]+(?:"
            + optional_space
            + r"\."
            + optional_space
            + r"[a-zA-Z0-9-]+)+"
        )
        person_label_pattern = (
            r"name|patient|customer|contact person|employee name|"
            r"नाम|रोगी|ग्राहक|संपर्क व्यक्ति|कर्मचारी नाम|नामित व्यक्ति"
        )
        email_label_pattern = r"email|e-mail|mail|ईमेल|ई-मेल|मेल"
        phone_label_pattern = r"phone|mobile|office|contact number|फोन|फ़ोन|मोबाइल|ऑफिस|मोबाइल नंबर|फोन नंबर|दूरभाष|टेलीफोन"
        address_label_pattern = r"address|residence|पता|निवासी|पते"
        id_label_pattern = (
            r"employee id|employee number|policy|account|gst ref|passport|"
            r"कर्मचारी आईडी|कर्मचारी संख्या|पॉलिसी|पॉलिसी नंबर|खाता|खाता संख्या|"
            r"जीएसटी संदर्भ|पासपोर्ट"
        )
        aadhaar_label_pattern = r"aadhaar|aadhar|aadhaar number|aadhar number|आधार|आधार संख्या"
        patterns = [
            {"name": "PAN_NUMBER", "regex": r"[A-Z]{5}[0-9]{4}[A-Z]{1}", "score": 0.95},
            {"name": "AADHAR_NUMBER", "regex": rf"[2-9२-९][{digit_class}]{{3}}(?:[\s-]?[{digit_class}]{{4}}){{2}}", "score": 0.95},
            {"name": "EMPLOYEE_ID", "regex": r"(?:EMP|ID|STAFF)[-:]?\s?[A-Z0-9]{3,12}", "score": 0.9},
            {"name": "EMAIL", "regex": email_pattern, "score": 0.9},
            {"name": "PHONE", "regex": rf"(?:\+?[{digit_class}]{{1,4}}[-.\s]?)?[{digit_class}]{{10}}", "score": 0.8},
            {"name": "PERSON", "regex": rf"(?im)^(?:{person_label_pattern})\s*{separator}\s*([^\n,]+)$", "score": 0.94, "group": 1},
            {"name": "PERSON", "regex": rf'(?im)^"(?:customer|ग्राहक|नाम|employee_name|employee name)"\s*:\s*"([^"\n]+)"', "score": 0.94, "group": 1},
            {"name": "PERSON", "regex": r"(?im)(?:^|\n)([^,\n]+),(?:[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+),(?:\+?[0-9०-९]{1,4}[-.\s]?)?[0-9०-९]{10},[A-Z0-9-]+$", "score": 0.9, "group": 1},
            {"name": "ADDRESS", "regex": rf"(?im)^(?:{address_label_pattern})\s*{separator}\s*([^\n]+)$", "score": 0.92, "group": 1},
            {"name": "EMAIL", "regex": rf"(?im)^(?:{email_label_pattern})\s*{separator}\s*({email_pattern})$", "score": 0.94, "group": 1},
            {"name": "EMAIL", "regex": rf'(?im)^"(?:email|ईमेल|ई-मेल)"\s*:\s*"({email_pattern})"', "score": 0.94, "group": 1},
            {"name": "PHONE", "regex": rf"(?im)^(?:{phone_label_pattern})\s*{separator}\s*((?:\+?[{digit_class}]{{1,4}}[-.\s]?)?[{digit_class}][{digit_class}\s-]{{8,}})$", "score": 0.94, "group": 1},
            {"name": "PHONE", "regex": rf'(?im)^"(?:phone|फोन|फ़ोन|mobile|मोबाइल)"\s*:\s*"((?:\+?[{digit_class}]{{1,4}}[-.\s]?)?[{digit_class}][{digit_class}\s-]{{8,}})"', "score": 0.94, "group": 1},
            {"name": "AADHAR_NUMBER", "regex": rf"(?im)^(?:{aadhaar_label_pattern})\s*{separator}\s*([2-9२-९][{digit_class}]{{3}}(?:[\s-]?[{digit_class}]{{4}}){{2}})$", "score": 0.96, "group": 1},
            {"name": "AADHAR_NUMBER", "regex": rf'(?im)^"(?:aadhaar|aadhar|आधार)"\s*:\s*"([2-9२-९][{digit_class}]{{3}}(?:[\s-]?[{digit_class}]{{4}}){{2}})"', "score": 0.96, "group": 1},
            {"name": "EMPLOYEE_ID", "regex": rf"(?im)^(?:{id_label_pattern})\s*{separator}\s*([A-Z0-9-]{{4,}})$", "score": 0.93, "group": 1},
            {"name": "EMPLOYEE_ID", "regex": r'(?im)^"(?:account|पॉलिसी|खाता|passport|पासपोर्ट)"\s*:\s*"([A-Z0-9-]{4,})"', "score": 0.93, "group": 1},
            {"name": "PERSON", "regex": rf"(?im)(?:^|\n)(?:श्री|श्रीमती|सुश्री|कुमारी|डॉ\.?|Dr\.?)\s+([{RedactionService.DEVANAGARI_CHARS}A-Za-z][^\n,]+)$", "score": 0.88, "group": 1},
        ]

        for p in patterns:
            matches = re.finditer(p["regex"], text)
            for match in matches:
                start, end = match.span(p.get("group", 0))
                candidate = RecognizerResult(
                    entity_type=p["name"],
                    start=start,
                    end=end,
                    score=p["score"]
                )
                existing_index = next(
                    (index for index, res in enumerate(results) if hasattr(res, 'start') and res.start == start),
                    None
                )
                if existing_index is None:
                    results.append(candidate)
                elif RedactionService.is_better_candidate(candidate, results[existing_index]):
                    results[existing_index] = candidate
        return results

    @staticmethod
    def get_pii_map(text: str, analysis_results: List[Any]) -> List[Dict[str, Any]]:
        import uuid
        pii_items = []
        for res in RedactionService.normalize_pii_map(analysis_results):
            if res.get('start') is not None:
                pii_items.append({
                    "id": str(uuid.uuid4()),
                    "start": res['start'],
                    "end": res['end'],
                    "entity_type": res['entity_type'],
                    "text": text[res['start']:res['end']],
                    "score": round(float(res.get('score', 0)), 2),
                    "active": True
                })
        return pii_items

    @staticmethod
    def redact_text_with_tokens(text: str, pii_map: List[Any]) -> str:
        """
        PRECISION TOKENIZATION: Replaces text with {PERSON}, [ID_1], or Custom Alias.
        """
        normalized_pii = RedactionService.normalize_pii_map(pii_map)
        sorted_pii = sorted(normalized_pii, key=lambda item: item.get('start', 0), reverse=True)
        
        redacted_text = text
        token_map = {} 
        entity_counts = {} 

        for pii in sorted_pii:
            p = pii.dict() if hasattr(pii, 'dict') else pii
            if not p.get('active', True):
                continue

            orig_text = p['text']
            entity = p['entity_type']
            alias = p.get('custom_alias') 
            
            # Formatting as requested: {ENTITY} or [Alias]
            key = (orig_text.lower(), entity)
            if key not in token_map:
                if alias:
                    token_map[key] = f"[{alias}]"
                else:
                    entity_counts[entity] = entity_counts.get(entity, 0) + 1
                    # Use {ENTITY} style for demo
                    token_map[key] = f"{{{entity}}}" if entity_counts[entity] == 1 else f"{{{entity}_{entity_counts[entity]}}}"

            token = token_map[key]
            
            # Precision replacement
            if 'start' in p and 'end' in p and p['start'] is not None:
                redacted_text = redacted_text[:p['start']] + token + redacted_text[p['end']:]
            else:
                redacted_text = redacted_text.replace(orig_text, token)

        return redacted_text, sorted_pii

    @staticmethod
    def normalize_pii_map(pii_map: List[Any]) -> List[Dict[str, Any]]:
        normalized = []
        for pii in pii_map:
            item = RedactionService.to_pii_dict(pii)
            if item.get('start') is None or item.get('end') is None:
                continue
            if item['end'] <= item['start']:
                continue
            normalized.append(item)

        normalized.sort(
            key=lambda item: (
                item['start'],
                -RedactionService.entity_priority(item),
                -float(item.get('score', 0)),
                -(item['end'] - item['start'])
            )
        )

        resolved = []
        for item in normalized:
            if not resolved:
                resolved.append(item)
                continue

            last_item = resolved[-1]
            if item['start'] >= last_item['end']:
                resolved.append(item)
                continue

            if RedactionService.is_better_candidate(item, last_item):
                resolved[-1] = item

        return resolved

    @staticmethod
    def entity_priority(item: Dict[str, Any]) -> int:
        entity_type = item.get('entity_type') if isinstance(item, dict) else getattr(item, 'entity_type', None)
        return RedactionService.ENTITY_PRIORITY.get(entity_type, 50)

    @staticmethod
    def to_pii_dict(pii: Any) -> Dict[str, Any]:
        if isinstance(pii, dict):
            return dict(pii)
        if hasattr(pii, 'dict'):
            return pii.dict()
        return {
            "start": getattr(pii, 'start', None),
            "end": getattr(pii, 'end', None),
            "entity_type": getattr(pii, 'entity_type', None),
            "score": getattr(pii, 'score', 0),
            "text": getattr(pii, 'text', None),
            "active": getattr(pii, 'active', True),
            "custom_alias": getattr(pii, 'custom_alias', None),
        }

    @staticmethod
    def is_better_candidate(candidate: Dict[str, Any], current: Dict[str, Any]) -> bool:
        candidate = RedactionService.to_pii_dict(candidate)
        current = RedactionService.to_pii_dict(current)
        candidate_rank = (
            RedactionService.entity_priority(candidate),
            float(candidate.get('score', 0)),
            candidate['end'] - candidate['start']
        )
        current_rank = (
            RedactionService.entity_priority(current),
            float(current.get('score', 0)),
            current['end'] - current['start']
        )
        return candidate_rank > current_rank

    @staticmethod
    def reidentify_text(redacted_text: str, pii_map: List[Any]) -> str:
        """
        RE-IDENTIFICATION: Swaps tokens (e.g. {PERSON}, {PERSON_2}) back to
        original text.  Rebuilds the exact same token → original mapping that
        redact_text_with_tokens produced so every numbered token is restored to
        its own distinct value instead of being collapsed into the first entity
        of that type.
        """
        # Replicate the ordering and counting from redact_text_with_tokens so
        # that {PERSON} → first person seen, {PERSON_2} → second, etc.
        items = [pii.dict() if hasattr(pii, 'dict') else pii for pii in pii_map]
        active_items = [p for p in items if p.get('active', True)]
        sorted_items = sorted(active_items, key=lambda x: x.get('start', 0), reverse=True)

        token_to_original: Dict[str, str] = {}
        seen_keys: set = set()
        entity_counts: Dict[str, int] = {}

        for p in sorted_items:
            orig_text = p.get('text', '')
            entity = p.get('entity_type', '')
            alias = p.get('custom_alias')
            key = (orig_text.lower(), entity)
            if key not in seen_keys:
                seen_keys.add(key)
                if alias:
                    token = f"[{alias}]"
                else:
                    entity_counts[entity] = entity_counts.get(entity, 0) + 1
                    token = f"{{{entity}}}" if entity_counts[entity] == 1 else f"{{{entity}_{entity_counts[entity]}}}"
                token_to_original[token] = orig_text

        # Replace longer tokens first so a shorter token like {PERSON} cannot
        # accidentally be a prefix-match inside a longer one like {PERSON_2}.
        final_text = redacted_text
        for token in sorted(token_to_original, key=len, reverse=True):
            final_text = final_text.replace(token, token_to_original[token])

        return final_text
