# PrivaTrace

**Secure, multilingual PII redaction platform — English & Hindi, on-premise, AI-powered.**

PrivaTrace detects and redacts Personally Identifiable Information (PII) from documents, images, and structured data without sending any data to external cloud services. All processing runs on your own infrastructure.

---

## Features

### 🛡️ Enterprise Security & Accountability (New!)
- **Zero-Trust Identity**: Firebase Authentication guards all core engine capabilities and API routes.
- **Privacy Audit Trail**: A tamper-evident local SQLite ledger records every action (who, what, when) without ever logging the sensitive PII itself.
- **Sovereign Data Isolation**: Multi-tenant S3 architecture. Files uploaded to the local Cloud Forge are segregated into `uploads/{user_email}/` and processed outputs are stored in `redacted/{user_email}/`, ensuring users cannot access each other's data.

### Intelligent PII Detection
- 20+ entity types: `PERSON`, `EMAIL`, `PHONE`, `AADHAR`, `PAN`, `UPI_ID`, `IFSC_CODE`, `BANK_ACCOUNT`, `GSTIN`, `PASSPORT_NUMBER`, `VOTER_ID`, `DRIVING_LICENSE`, `ADDRESS`, `ORG`, and more
- Microsoft Presidio NER engine with custom India-specific regex recognisers
- Automatic language detection — Devanagari fast-path + `langdetect` fallback
- Mixed English + Hindi documents handled in a single pass
- Confidence score shown per entity; individual items can be toggled off before redacting

### Precision Redaction
- Token-based output: `{PERSON}`, `{EMAIL}`, `{PHONE_2}` — readable and auditable
- Custom aliases per entity (`[Client-A]` instead of `{PERSON}`)
- Pixel-level black-box burn-in for images (PNG/JPG)
- Page-by-page burn-in for PDFs exported as redacted multi-page PDF
- Character-offset replacement — no accidental double-replacement

### Secure Chat
- Type a prompt containing PII → backend redacts before forwarding to Ollama LLM
- Ollama never sees real personal data
- Response re-identified with original values and shown in full in the UI
- Full trace displayed: original → redacted prompt → raw AI response → re-identified

### Cloud Document Ingest (AWS S3)
- S3 Sentinel background worker polls `uploads/` prefix every 8 seconds
- Auto-download → OCR/extract → language detect → PII analysis
- Redacted artefact uploaded to `redacted/` prefix with bidirectional S3 metadata
- 3-layer idempotency: in-memory set → Redis `SET NX EX` → S3 object metadata

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18, Vite, Tailwind CSS, Firebase Web SDK |
| **Backend** | FastAPI, Python 3.10, SQLite (Audit Log) |
| PII Engine | Microsoft Presidio, spaCy `en_core_web_sm`, custom regex |
| OCR | Tesseract (EN + HI), pdf2image / Poppler |
| LLM | Ollama (`qwen2.5:1.5b` default, configurable) |
| Cache / Coordination | Redis |
| Cloud Ingest | AWS S3, boto3 |
| Containers | Docker Compose |
| Testing | pytest, Playwright E2E |

---

## Project Structure

```
PrivaTrace/
├── backend/
│   ├── main.py               # FastAPI routes
│   ├── worker.py             # S3 Sentinel background worker
│   ├── services/
│   │   ├── auth.py           # Firebase Token validation
│   │   ├── audit.py          # SQLite Privacy Audit Trail
│   │   ├── redaction.py      # Presidio + custom recognisers
│   │   ├── extract.py        # File/OCR extraction
│   │   ├── ollama_trace.py   # Secure Chat LLM pipeline
│   │   └── storage.py        # S3 operations + metadata
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── components/
│   │       ├── Vault/        # Main upload + analysis dashboard
│   │       ├── Chat/         # Secure Chat UI
│   │       ├── Navigation/   # Sidebar
│   │       └── Settings/     # Config panel
│   └── Dockerfile
├── scripts/
│   ├── all.bat               # Build + start full stack
│   ├── all-test.bat          # Build + start + run all tests
│   ├── backend.bat           # Rebuild backend only
│   ├── frontend.bat          # Rebuild frontend only
│   ├── test-live-api.bat     # API smoke tests
│   └── test-ui-e2e.bat       # Playwright E2E tests
├── cloud/
│   ├── cloud_init.sh         # Ubuntu EC2 bootstrap
│   ├── arm_cloud_init.sh     # Graviton EC2 bootstrap
│   └── lambda_function.py    # S3-event Lambda (future)
├── tests/
│   └── run_live_api_tests.py
├── docker-compose.yml
├── .env.example
├── DEPLOYMENT.md
└── TESTING.md
```

---

## Getting Started

### 1. Clone and configure

```bat
git clone https://github.com/Jhalakk12/PrivaTrace.git
cd PrivaTrace
copy .env.example .env
```

Edit `.env` with your AWS credentials and Ollama URL (S3 ingest is optional).

### 2. Start the stack

```bat
scripts\all.bat
```

### 3. Pull the Ollama model (first time only)

```bat
docker exec -it privatrace-ollama ollama pull qwen2.5:1.5b
```

### 4. Open the app

**http://localhost:3000**

---

## Usage

| Tab | What it does |
|---|---|
| **Vault** | Upload a file or paste text → analyze → review detected PII → redact → download |
| **Cloud Forge** | Browse S3-ingested documents, review and finalize redaction |
| **Secure Chat** | Chat with the on-premise LLM — PII is auto-redacted from your prompts |
| **Settings** | Configure Ollama model, S3 bucket |

---

## Running Tests

```bat
REM API smoke tests (stack must be running)
scripts\test-live-api.bat

REM Playwright UI end-to-end tests
scripts\test-ui-e2e.bat
```

See [TESTING.md](TESTING.md) for full coverage details.

---

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for:
- Environment variable reference
- Rebuilding individual services
- Ollama model management
- AWS EC2 / cloud deployment
- Build performance notes

---

## Supported File Types

| Format | Detection | Redaction output |
|---|---|---|
| `.txt`, `.md` | Text NER | Redacted `.txt` |
| `.csv` | Column-aware NER | Redacted `.txt` |
| `.json` | Key-value NER | Redacted `.txt` |
| `.html`, `.xml` | Markup-stripped NER | Redacted `.txt` |
| `.docx` | MarkItDown extraction → NER | Redacted `.txt` |
| `.pptx` | MarkItDown extraction → NER | Redacted `.txt` |
| `.xlsx` | MarkItDown + openpyxl extraction → NER | Redacted `.txt` |
| `.png`, `.jpg` | OCR → NER | Redacted image with black-box burn-in |
| `.pdf` | Page render → OCR → NER | Redacted multi-page PDF |

---

## Supported Entities

`PERSON` · `EMAIL_ADDRESS` · `PHONE_NUMBER` · `AADHAR_NUMBER` · `PAN_NUMBER` · `UPI_ID` · `IFSC_CODE` · `BANK_ACCOUNT_NUMBER` · `GSTIN` · `PASSPORT_NUMBER` · `VOTER_ID` · `DRIVING_LICENSE` · `EMPLOYEE_ID` · `CREDIT_CARD` · `DEBIT_CARD` · `PIN_CODE` · `URL` · `IP_ADDRESS` · `DATE_TIME` · `LOCATION`

---

## Contributions

### Primary Developer (Led end-to-end development)
**Jhalak Kapila**

---

## License

## License

This project is licensed under the MIT License.
