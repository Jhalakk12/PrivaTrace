# PrivaTrace — Architecture

## Overview

PrivaTrace is a **fully on-premise PII redaction platform**. No document content ever leaves the host infrastructure. All ML inference, OCR, and LLM calls run inside Docker containers on the same machine or VM.

```
Browser (React)
     │
     │  HTTP / REST  (port 3000 proxy → 8001)
     ▼
FastAPI Backend  ──────────────────────────────────────┐
     │                                                  │
     ├── AuthService       (Firebase Token Validation)      │
     ├── AuditService      (SQLite Privacy Ledger)          │
     ├── RedactionService  (Presidio + custom regex)        │
     ├── ExtractionService (MarkItDown / OCR / Native)      │
     ├── StorageService    (boto3 / S3)                     │
     └── OllamaTrace       (Secure Chat pipeline)           │
                                                        │
     Background thread ────────────────────────────────┘
     S3 Sentinel Worker
          │
          ├── Redis  (distributed claim lock, port 6379)
          ├── AWS S3 (uploads/ + redacted/ prefixes)
          └── registry (in-memory CloudRegistry)
                                  │
                          FastAPI queue endpoints
                          (/api/s3/next, /api/s3/queue)
```

---

## Component Map

### 1. Frontend — `frontend/`

| File | Purpose |
|---|---|
| `src/components/Vault/Dashboard.jsx` | Main workspace: upload, PII review, accept/reject, finalize |
| `src/components/Chat/SecureChat.jsx` | Secure Chat: PII-scrubbed prompt → Ollama → re-identified response |
| `src/components/Navigation/Sidebar.jsx` | Mode switcher (Local / Cloud Forge / Secure Chat) |
| `src/components/Settings/ConfigPanel.jsx` | Runtime config (model, language override) |
| `src/logger.js` | ECS-structured browser logger; ships ERROR/WARN to `POST /api/log` |

**Cloud Forge mode** runs a 5-second poller:
1. `GET /api/s3/queue` — non-destructive peek for depth badge
2. `GET /api/s3/next` — pops the next file from the in-memory queue, loads it into the workspace
3. Human reviews PII, clicks **Finalize** → `POST /api/redact`
4. Backend uploads to `redacted/` on S3 and stamps `x-amz-meta-redacted-key` on the source object
5. **Next File** button calls `advanceToNextFile()` — clears document state, restarts the poller

---

### 2. Backend — `backend/`

#### `main.py` — FastAPI application

| Route | Method | Purpose |
|---|---|---|
| `/api/analyze` | POST | Upload file → extract text → PII analysis → return `pii_map + coords` |
| `/api/redact` | POST | Apply redactions → burn image/PDF → optionally upload to S3 → presigned download URL |
| `/api/download/{filename}` | GET | Serve redacted file from `temp_vault/` (local mode fallback) |
| `/api/s3/webhook` | POST | Lambda/SNS event: download file, analyze, push to `registry.queue` |
| `/api/s3/next` | GET | Pop next item from `registry.queue` for Cloud Forge UI |
| `/api/s3/queue` | GET | Non-destructive peek — returns current queue depth |
| `/api/chat` | POST | Secure Chat pipeline |
| `/api/log` | POST | Receive structured log events from the browser |
| `/api/purge` | POST | Clear `temp_vault` and in-memory queue |
| `/api/audit` | GET | Fetch the authenticated user's privacy audit logs |

**Security Middleware:** All core endpoints enforce `get_current_user` dependency, requiring a valid Firebase JWT.
**Audit Logging:** Critical actions (Analyze, Redact, Chat) emit immutable records to `backend/audit.db` via `AuditService`.

**HTTP access log middleware** emits one ECS-structured JSON line per request (uvicorn's own `--no-access-log` is disabled in the Dockerfile to prevent duplicates).

#### `worker.py` — S3 Sentinel

Runs in a background daemon thread started at FastAPI startup.

```
Every 8 seconds:
  list_s3_files("uploads/")
    └── for each key:
         head_object → read metadata
         ├── detected-language=blank           → analyze (first time seen)
         ├── detected-language=set,
         │   redacted-key=blank                → re-queue (analyzed but not yet finalized)
         └── both set                          → skip (fully done)

  if worth processing:
    _try_claim(s3_key)                         → Redis SET NX EX 300
    download_from_s3 → ExtractionService → RedactionService
    stamp x-amz-meta-detected-language on source object
    registry.queue.append(...)
    registry.s3_key_map[file_id] = s3_key      → durable lookup, never popped
```

**Redis claim lock** prevents duplicate processing across multiple backend replicas. Degrades gracefully to single-node mode if Redis is unreachable (`_redis_unavailable` flag set once, no retry flood).

#### `services/redaction.py` — PII Engine

- **Presidio `AnalyzerEngine`** backed by `spaCy en_core_web_sm`
- **20+ custom `PatternRecognizer`** types covering India-specific IDs:
  `AADHAR`, `PAN`, `UPI_ID`, `IFSC_CODE`, `BANK_ACCOUNT`, `GSTIN`, `PASSPORT_NUMBER`, `VOTER_ID`, `DRIVING_LICENSE`, `PIN_CODE`, `VEHICLE_REGISTRATION`, `RATION_CARD`, `ESI_NUMBER`, `EPFO_UAN`
- **Devanagari-aware**: digit class `[0-9०-९]` used in every numeric regex
- **Language detection**: Unicode script fast-path for Hindi → `langdetect` fallback for ambiguous text
- **Token substitution**: `{ENTITY_TYPE}` or `{ENTITY_TYPE_N}` for duplicates; custom alias support

#### `services/extract.py` — Document Extraction

| Input type | Method |
|---|---|
| `.txt`, `.md`, `.csv`, `.json` | Direct read with encoding fallback (`utf-8 → utf-16 → cp1252 → latin-1`) |
| `.html`, `.htm`, `.xml` | Strip markup, preserve line structure |
| `.pptx` | **python-pptx** native: slides → shapes → text + tables |
| `.docx` | **python-docx** native: paragraphs + tables |
| `.xlsx` | **openpyxl** native: sheets → rows as TSV |
| `.pdf` | MarkItDown → fallback OCR (pdf2image + Tesseract) |
| `.png`, `.jpg`, `.jpeg` | MarkItDown → fallback `pytesseract.image_to_data` (returns text + word coords) |
| Other | MarkItDown general converter |

> **Why bypass MarkItDown for Office formats?** MarkItDown wraps content in `**bold**`, `## headers`, `| table |` markdown which corrupts NER regex patterns and Presidio span offsets. Native extraction yields clean `Label: Value` lines.

#### `services/storage.py` — S3 Operations

| Method | Purpose |
|---|---|
| `upload_to_s3` | Upload with optional user-metadata dict |
| `download_from_s3` | Download to local `temp_vault/` path |
| `generate_presigned_url` | 1-hour presigned GET URL for redacted file download |
| `list_s3_files` | List by prefix for sentinel scan |

#### `backend/logger.py` — Structured Logging

ECS (Elastic Common Schema)-compatible JSON emitted to stdout. Fields: `@timestamp`, `log.level`, `service.name`, `log.logger`, `event.action`, `event.outcome`, `error.message`. Ingestible by Splunk, Microsoft Sentinel, Elastic, QRadar with zero transform.

---

### 3. Secure Chat Pipeline — `services/ollama_trace.py`

```
User prompt
    │
    ▼
RedactionService.redact_text_with_tokens(prompt)
    │  → {PERSON}, {EMAIL} tokens replace real values
    │  → pii_map keeps offset→original mapping
    ▼
POST http://ollama:11434/api/generate
    │  (Ollama never sees real PII)
    ▼
Re-identify: replace tokens back with original values
    ▼
Structured trace returned to UI:
  { original, redacted_prompt, raw_response, reidentified_response }
```

---

### 4. Data Flow — Local Mode

```
User uploads file
       │
       ▼
POST /api/analyze
  ExtractionService → text + coords
  RedactionService  → pii_map
       │
       ▼
UI: human reviews, toggles entities, sets custom aliases
       │
       ▼
POST /api/redact
  Image/PDF → pixel burn-in (Pillow / pdf2image)
  Text      → token substitution
  Save to temp_vault/redacted_{filename}
       │
       ▼
GET /api/download/{filename}  (FileResponse from temp_vault)
```

---

### 5. Data Flow — Cloud Forge Mode

```
S3 bucket: uploads/document.pdf
       │
       ▼  (S3 event → Lambda → POST /api/s3/webhook)
       │   or S3 Sentinel poll every 8s
       ▼
worker.py: download → extract → analyze
  stamp x-amz-meta-detected-language on source
  registry.queue.append(item)
  registry.s3_key_map[file_id] = s3_key
       │
       ▼
Frontend polls GET /api/s3/next
  Workspace loads with pre-analysed text + pii_map
       │
       ▼
Human reviews → POST /api/redact (includes s3_key)
  Upload redacted file → S3 redacted/redacted_{filename}
  Stamp x-amz-meta-redacted-key on source object
       │
       ▼
download_url = presigned URL (1 hour) to S3 redacted/ key
```

**S3 metadata state machine per object:**

| `x-amz-meta-detected-language` | `x-amz-meta-redacted-key` | Sentinel action |
|---|---|---|
| _(blank)_ | _(blank)_ | Analyze + queue |
| `en` / `hi` | _(blank)_ | Re-queue (not yet finalized by human) |
| `en` / `hi` | `redacted/...` | Skip (fully done) |

---

### 6. Idempotency Layers

Three independent guards prevent double-processing the same S3 object:

1. **In-memory set** (`registry.claimed`) — fastest, same-process guard
2. **Redis `SET NX EX 300`** — distributed, multi-replica guard (5 min TTL)
3. **S3 object metadata** (`x-amz-meta-redacted-key`) — durable, survives restart

---

### 7. Deployment

```
docker-compose up -d --build
```

| Container | Image | Port |
|---|---|---|
| `privatrace-backend` | Python 3.10-slim + Tesseract | 8001→8000 |
| `privatrace-frontend` | Node 18 + Vite | 3000→3000 |
| `privatrace-redis` | redis:alpine | 6379 |
| `privatrace-ollama` | ollama/ollama:latest | 11434 |
| `privatrace-localstack` | localstack/localstack | 4566 |

Volumes:
- `./backend → /app` (live reload without rebuild)
- `./temp_vault → /app/temp_vault` (redacted files shared between host and container)
- `ollama_data` named volume (persists downloaded models)

See [DEPLOYMENT.md](DEPLOYMENT.md) for cloud (EC2) deployment via `cloud/cloud_init.sh`.
