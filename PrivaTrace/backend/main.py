from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import shutil
import time as _time
import uuid
import re
import threading
import aiofiles
from logger import get_logger

log = get_logger(__name__)

MAX_UPLOAD_BYTES = 50 * 1024 * 1024   # 50 MB hard cap
CHUNK_SIZE       = 1 * 1024 * 1024    # stream in 1 MB chunks
from PIL import Image, ImageDraw
from pdf2image import convert_from_path
from services.redaction import RedactionService
from services.extract import ExtractionService
from services.storage import StorageService
from services.audit import AuditService
from worker import registry, start_s3_sentinel
from services.auth import get_current_user
import requests
import json

app = FastAPI(title="PrivaTrace Core v4.19", version="4.19")
DEFAULT_OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
audit_service = AuditService()

# HTTP access log — one JSON line per request
@app.middleware("http")
async def _access_log(request: Request, call_next):
    t0 = _time.monotonic()
    response = await call_next(request)
    duration_ms = round((_time.monotonic() - t0) * 1000, 1)
    outcome = "success" if response.status_code < 400 else "failure"
    log.info(
        "http_request",
        extra={
            "event_action": "http_request",
            "event_outcome": outcome,
            "http_method": request.method,
            "http_path": request.url.path,
            "http_status": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMP_DIR = "temp_vault"
os.makedirs(TEMP_DIR, exist_ok=True)

@app.on_event("startup")
async def startup_event():
    # Start the Sentinel Poller (Backup for local simulation)
    thread = threading.Thread(target=start_s3_sentinel, daemon=True)
    thread.start()

def clear_temp_vault():
    for f in os.listdir(TEMP_DIR):
        p = os.path.join(TEMP_DIR, f)
        try:
            if os.path.isfile(p): os.unlink(p)
            elif os.path.isdir(p): shutil.rmtree(p)
        except: pass

clear_temp_vault()

# Models
class PiiItem(BaseModel):
    text: str
    entity_type: str
    active: bool = True
    custom_alias: Optional[str] = None
    start: Optional[int] = None
    end: Optional[int] = None

class RedactRequest(BaseModel):
    file_id: Optional[str] = None
    filename: str
    text: str
    pii_map: List[PiiItem]
    language: str = "en"
    save_to_s3: bool = False
    coords: Optional[List[Dict[str, Any]]] = None
    s3_key: Optional[str] = None  # original S3 key; provided by frontend for cloud-mode files

class ChatRequest(BaseModel):
    prompt: str
    model: str = DEFAULT_OLLAMA_MODEL

class S3Webhook(BaseModel):
    bucket: str
    key: str
    source: str
    event_time: str

class FrontendLogEntry(BaseModel):
    """Payload sent by the browser logger for ERROR/WARN events."""
    timestamp: Optional[str] = None
    level: Optional[str] = None
    action: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None

@app.get("/api/s3/queue")
async def get_s3_queue(user: dict = Depends(get_current_user)):
    user_email = user.get("email", "default")
    return {"queue": registry.get_user_queue(user_email)}

@app.get("/api/s3/next")
async def get_next_s3(user: dict = Depends(get_current_user)):
    user_email = user.get("email", "default")
    user_queue = registry.get_user_queue(user_email)
    if user_queue:
        return user_queue.pop(0)
    return {}

@app.post("/api/s3/reset")
async def reset_s3(user: dict = Depends(get_current_user)):
    user_email = user.get("email", "default")
    registry.clear(user_email)
    return {"status": "Registry Cleared"}

@app.post("/api/s3/webhook")
async def s3_webhook(webhook: S3Webhook):
    """THE MASTER WEBHOOK: Handle real-time signals from AWS Lambda."""
    storage = StorageService()
    file_id = str(uuid.uuid4())
    filename = os.path.basename(webhook.key)
    local_path = os.path.join(TEMP_DIR, f"{file_id}_{filename}")
    
    log.info("s3_webhook_received", extra={"event_action": "s3_webhook_received", "event_outcome": "unknown", "s3_key": webhook.key, "source": webhook.source})
    
    if storage.download_from_s3(webhook.key, local_path):
        extraction = ExtractionService.extract_text_from_file(local_path)
        text = extraction["text"] if isinstance(extraction, dict) else str(extraction)
        coords = extraction["coords"] if isinstance(extraction, dict) else []
        analysis_results = RedactionService.analyze_text(text)
        pii_map = RedactionService.get_pii_map(text, analysis_results)
        
        parts = webhook.key.split('/')
        user_email = "default"
        if len(parts) >= 3 and '@' in parts[1]:
            user_email = parts[1]

        registry.s3_key_map[file_id] = webhook.key  # durable lookup for redact endpoint
        registry.get_user_queue(user_email).append({
            "id": file_id,
            "filename": filename,
            "s3_key": webhook.key,
            "text": text,
            "pii_map": pii_map,
            "coords": coords,
            "status": "LIVE FROM CLOUD"
        })
        log.info("webhook_processing_complete", extra={"event_action": "webhook_processing_complete", "event_outcome": "success", "file_name": filename, "s3_key": webhook.key})
    return {"status": "Success"}

@app.get("/api/audit")
async def get_audit_logs(user: dict = Depends(get_current_user)):
    user_email = user.get("email")
    logs = audit_service.get_user_history(user_email)
    return {"logs": logs}

@app.post("/api/analyze")
async def analyze_file(file: UploadFile = File(...), language: str = Form("auto"), user: dict = Depends(get_current_user)):
    file_id = str(uuid.uuid4())
    temp_path = os.path.join(TEMP_DIR, f"{file_id}_{file.filename}")

    # Stream upload to disk in 1 MB chunks — never loads entire file into memory
    # and does not block the event loop.
    received = 0
    async with aiofiles.open(temp_path, "wb") as buffer:
        while True:
            chunk = await file.read(CHUNK_SIZE)
            if not chunk:
                break
            received += len(chunk)
            if received > MAX_UPLOAD_BYTES:
                await buffer.close()
                os.unlink(temp_path)
                raise HTTPException(
                    status_code=413,
                    detail=f"File too large. Maximum allowed size is {MAX_UPLOAD_BYTES // (1024*1024)} MB."
                )
            await buffer.write(chunk)

    try:
        extraction = ExtractionService.extract_text_from_file(temp_path)
        text = extraction["text"] if isinstance(extraction, dict) else str(extraction)
        coords = extraction["coords"] if isinstance(extraction, dict) else []
        analysis_results = RedactionService.analyze_text(text, language)
        pii_map = RedactionService.get_pii_map(text, analysis_results)
        
        audit_service.log_event(
            user_email=user.get("email"),
            action="File Analysis (Local Vault)",
            target_object=file.filename
        )
        return {"file_id": file_id, "filename": file.filename, "text": text, "pii_map": pii_map, "coords": coords}
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/redact")
async def redact_file(req: RedactRequest, user: dict = Depends(get_current_user)):
    is_doc = req.filename.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg'))
    redacted_filename = f"redacted_{req.filename}"
    if not is_doc and not redacted_filename.endswith('.txt'): redacted_filename += ".txt"
        
    redacted_path = os.path.join(TEMP_DIR, redacted_filename)
    original_target = next((f for f in os.listdir(TEMP_DIR) if f.startswith(str(req.file_id))), req.filename)
    original_path = os.path.join(TEMP_DIR, original_target)

    # 1. VISUAL BURN
    ext = os.path.splitext(req.filename)[1].lower()
    active_texts = [p.text.lower() for p in req.pii_map if p.active]
    redacted_text, _ = RedactionService.redact_text_with_tokens(req.text, req.pii_map)

    if ext in ('.png', '.jpg', '.jpeg') and os.path.exists(original_path) and req.coords:
        try:
            image = Image.open(original_path).convert("RGB")
            draw = ImageDraw.Draw(image)
            for cord in req.coords:
                if cord.get('page', 0) == 0 and any(cord['text'].lower() in at for at in active_texts):
                    draw.rectangle(
                        [cord['left'], cord['top'], cord['left'] + cord['width'], cord['top'] + cord['height']],
                        fill="black", outline="black"
                    )
            image.save(redacted_path)
        except Exception:
            with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)

    elif ext == '.pdf' and os.path.exists(original_path) and req.coords:
        try:
            pages = convert_from_path(original_path)
            redacted_pages = []
            for i, page in enumerate(pages):
                draw = ImageDraw.Draw(page)
                for cord in req.coords:
                    if cord.get('page', 0) == i and any(cord['text'].lower() in at for at in active_texts):
                        draw.rectangle(
                            [cord['left'], cord['top'], cord['left'] + cord['width'], cord['top'] + cord['height']],
                            fill="black", outline="black"
                        )
                redacted_pages.append(page)
            if redacted_pages:
                redacted_pages[0].save(redacted_path, "PDF", save_all=True, append_images=redacted_pages[1:])
            else:
                with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)
        except Exception:
            with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)

    else:
        with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)

    # CLOUD AUTO-SYNC: The "Sovereign Hand-off"
    original_s3_key = (
        req.s3_key
        or registry.s3_key_map.get(str(req.file_id))
    )
    # Also check the user's queue as a fallback
    user_email = user.get("email", "default")
    if not original_s3_key:
        original_s3_key = next((item['s3_key'] for item in registry.get_user_queue(user_email) if item['id'] == req.file_id), None)
        
    is_cloud_file = original_s3_key is not None
    if req.save_to_s3 or is_cloud_file:
        storage = StorageService()
        key_name = f"redacted/{user_email}/redacted_{req.filename}"
        detected_langs = RedactionService.detect_language(req.text)

        s3_metadata = {
            "detected-language": ",".join(detected_langs),
            "pii-entity-count": str(len(req.pii_map)),
            "source-filename": req.filename,
            "source-key": original_s3_key or "",
        }
        storage.upload_to_s3(redacted_path, key_name, metadata=s3_metadata)

        # Back-reference: stamp the original S3 object with the redacted file's key
        if original_s3_key:
            try:
                head = storage.s3.head_object(Bucket=storage.bucket_name, Key=original_s3_key)
                merged_meta = {**head.get("Metadata", {}), "redacted-key": key_name}
                storage.s3.copy_object(
                    Bucket=storage.bucket_name,
                    CopySource={"Bucket": storage.bucket_name, "Key": original_s3_key},
                    Key=original_s3_key,
                    Metadata=merged_meta,
                    MetadataDirective="REPLACE",
                )
            except Exception as meta_err:
                log.warning("s3_metadata_update_failed", extra={"event_action": "s3_metadata_update", "event_outcome": "failure", "file_name": req.filename, "error_message": str(meta_err)})

        log.info("s3_upload_success", extra={"event_action": "s3_upload", "event_outcome": "success", "file_name": req.filename, "s3_key": key_name})

        presigned = storage.generate_presigned_url(key_name)
        download_url = presigned if presigned else f"/api/download/{redacted_filename}"
        
        audit_service.log_event(
            user_email=user_email,
            action="Redact File (Sovereign Cloud)",
            target_object=req.filename
        )
        return {"status": "Success", "download_url": download_url, "redacted_text": redacted_text, "is_document": is_doc, "cloud_synced": True}

    audit_service.log_event(
        user_email=user_email,
        action="Redact File (Local Vault)",
        target_object=req.filename
    )
    return {"status": "Success", "download_url": f"/api/download/{redacted_filename}", "redacted_text": redacted_text, "is_document": is_doc, "cloud_synced": True}

@app.post("/api/purge")
async def purge_vault(user: dict = Depends(get_current_user)):
    clear_temp_vault()
    user_email = user.get("email", "default")
    registry.clear(user_email)
    return {"status": "Success"}

@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(TEMP_DIR, filename)
    if not os.path.exists(file_path): raise HTTPException(status_code=404)
    return FileResponse(file_path, filename=filename, media_type="application/octet-stream")

@app.post("/api/log")
async def frontend_log(entry: FrontendLogEntry):
    """Receive structured log events from the browser and emit them into the SIEM stream."""
    level = (entry.level or "ERROR").upper()
    action = entry.action or "frontend_event"
    extra = {
        "event_action": action,
        "event_outcome": "failure" if level in ("ERROR", "WARN") else "success",
        **(entry.extra or {}),
    }
    getattr(log, level.lower(), log.error)(f"[ui] {action}", extra=extra)
    return {"status": "ok"}

@app.post("/api/chat")
async def secure_chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    """
    SECURE CHAT PIPELINE: Redact -> Ollama -> Re-Identify
    """
    try:
        # Step 1: Analyze & Redact the user's prompt locally
        analysis = RedactionService.analyze_text(req.prompt)
        pii_items = RedactionService.get_pii_map(req.prompt, analysis)
        redacted_prompt, pii_map = RedactionService.redact_text_with_tokens(req.prompt, pii_items)
        
        # Step 2: Forward ONLY the redacted prompt to Ollama
        ollama_url = os.getenv("OLLAMA_URL", "http://host.docker.internal:11434")
        response = requests.post(f"{ollama_url}/api/generate", json={
            "model": req.model or DEFAULT_OLLAMA_MODEL,
            "prompt": f"Answer concisely: {redacted_prompt}",
            "stream": False
        }, timeout=45)
        
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="Ollama Node Offline")
            
        ollama_raw_response = response.json().get("response", "AI is silent...")
        
        # Step 3: Re-Identify the AI response locally (restores PII)
        final_response = RedactionService.reidentify_text(ollama_raw_response, pii_map)
        
        audit_service.log_event(
            user_email=user.get("email"),
            action="Secure Chat Message",
            target_object="Ollama LLM"
        )
        
        return {
            "original_prompt": req.prompt,
            "redacted_prompt": redacted_prompt,
            "ollama_raw_response": ollama_raw_response,
            "final_response": final_response
        }
    except Exception as e:
        log.error("chat_pipeline_error", extra={"event_action": "secure_chat", "event_outcome": "failure"}, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
