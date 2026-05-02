# PrivaTrace Test Guide

This project currently uses a live API smoke test suite.

It also now includes a live UI E2E suite for demo validation.

The tests call the running backend API at `http://localhost:8001/api` and verify that analysis and redaction still work across supported file types and languages.

> [!WARNING]
> **Enterprise Auth Update:** Since the addition of Firebase Zero-Trust Authentication, all API and E2E tests must be run with a valid Firebase ID token or by authenticating via the Auth Modal. If automated tests fail with `401 Unauthorized`, ensure your test environment provides a mock token or bypasses the auth dependency in `backend/main.py`.

## What These Tests Cover

The smoke suite in `tests/run_live_api_tests.py` currently checks:

- English text files
- Hindi text files
- English CSV and JSON text cases
- Hindi CSV and JSON text cases
- English OCR image cases
- Hindi OCR image cases
- English PDF document cases
- Structured identity and finance entities such as:
  - `UPI_ID`
  - `IFSC_CODE`
  - `BANK_ACCOUNT`
  - `PIN_CODE`
  - `VOTER_ID`
  - `CREDIT_CARD`
  - `DEBIT_CARD`
  - `PASSPORT_NUMBER`
  - `DRIVING_LICENSE`
  - `GSTIN`

The tests validate that:

- the API responds successfully
- PII entities are detected
- redaction succeeds
- OCR/document cases return coordinates when expected
- expected redaction tokens are present in the redacted output

The live UI E2E suite in `frontend/e2e/live-backend.spec.js` currently checks:

- navigation between Vault, Secure Chat, and Settings
- English direct-text analysis through the real backend
- Hindi direct-text analysis through the real backend
- text file upload analysis through the real backend
- image upload with OCR-driven analysis through the real backend
- end-to-end redaction finalization from the browser UI
- download link availability after successful redaction
- downloadable redacted artifact availability for uploaded files
- an optional Secure Chat browser flow when Ollama is running

The UI suite validates that:

- the frontend loads and renders correctly
- the browser is calling the real backend, not mocked endpoints
- detected entities appear in the UI flow before finalization
- finalized output shows redaction tokens in the UI
- demo-critical flows remain usable after frontend changes

## Main Commands

### Run live UI E2E tests

Use this when you want to validate the actual frontend against the real backend:

```powershell
scripts\test-ui-e2e.bat
```

This starts the Vite frontend automatically through Playwright and expects the backend API to already be running at `http://localhost:8001`.

It runs the browser tests in `frontend/e2e/live-backend.spec.js` against the real application UI.

If you also want the chat flow to run, start Ollama and set:

```powershell
set PRIVATRACE_RUN_CHAT_E2E=1
scripts\test-ui-e2e.bat
```

### Run tests only

Use this when the stack is already running:

```powershell
scripts\test-live-api.bat
```

This does **not** build or deploy containers.

### Build, deploy, then run tests

Use this when you want a full end-to-end refresh before testing:

```powershell
scripts\all-test.bat
```

This **does**:

- build the backend and frontend
- start or refresh the full stack
- run the live smoke test suite
- run the live UI E2E suite

### Build and deploy without tests

```powershell
scripts\all.bat
```

This builds and starts the full stack, but does **not** run tests.

## Language and Content Filters

You can narrow the smoke suite with command-line filters.

Examples:

```powershell
scripts\test-live-api.bat --language en
scripts\test-live-api.bat --language hi
scripts\test-live-api.bat --content-type text
scripts\test-live-api.bat --content-type image
scripts\test-live-api.bat --content-type document
scripts\all-test.bat --language hi --content-type image
```

Supported values:

- `--language en`
- `--language hi`
- `--language all`
- `--content-type text`
- `--content-type image`
- `--content-type document`
- `--content-type all`

## Script Behavior

### `scripts\test-live-api.bat`

- Runs `tests/run_live_api_tests.py`
- Uses the local virtual environment Python if available
- Falls back to `python` on `PATH` if needed
- Assumes the stack is already available

### `scripts\all-test.bat`

- Calls `scripts\all.bat`
- Then calls `scripts\test-live-api.bat`
- Then calls `scripts\test-ui-e2e.bat`
- Best choice after code changes that affect detection, extraction, OCR, or API behavior

### `scripts\all.bat`

- Builds and starts the full stack using the compose helper scripts
- Detects Docker or Podman automatically through `scripts\compose-up.bat`

### `scripts\test-ui-e2e.bat`

- Runs Playwright against the real UI in `frontend/`
- Starts the frontend dev server automatically
- Uses the live backend API at `http://localhost:8001/api`
- Best for demo-path validation of navigation, analysis, and redaction flows
- Covers English text, Hindi text, text-file upload, and image-upload browser flows
- Can optionally run the chat flow when `PRIVATRACE_RUN_CHAT_E2E=1`

## Output

The smoke suite writes its summary to:

```text
tests/live_api_test_summary.json
```

This file includes:

- total test count
- pass/fail counts
- per-case entity detection results
- previews of analyzed and redacted text

The UI E2E suite writes Playwright artifacts under:

```text
frontend/playwright-report/
frontend/test-results/
```

These artifacts include:

- an HTML Playwright report
- failure screenshots
- failure videos
- trace data on retries

## Recommended Usage

Use these workflows depending on what changed:

- Small test rerun against an already running stack:
  - `scripts\test-live-api.bat`
- Backend detection or OCR changes:
  - `scripts\all-test.bat`
- Frontend-only changes:
  - `scripts\all.bat`
  - optionally `scripts\test-live-api.bat` if API behavior also changed
- Demo flow verification with the real UI:
  - `scripts\test-ui-e2e.bat`

Recommended split:

- use `scripts\test-live-api.bat` to validate detection behavior and backend extraction
- use `scripts\test-ui-e2e.bat` to validate the actual user-visible demo flow in the browser
- use `scripts\all-test.bat` when you want deploy + API validation + UI validation in one command

## Short Answer: Do these run both build and deploy?

- `scripts\test-live-api.bat`: No
- `scripts\all-test.bat`: Yes
- `scripts\all.bat`: Yes, but without tests
- `scripts\test-ui-e2e.bat`: No, it assumes the backend is already running
