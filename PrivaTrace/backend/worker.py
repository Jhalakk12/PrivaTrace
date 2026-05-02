import os
import time
import uuid
import threading
import redis as redis_lib
from services.storage import StorageService
from services.redaction import RedactionService
from services.extract import ExtractionService
from logger import get_logger

log = get_logger(__name__)

# Lazy Redis client — shared across all sentinel calls.
# Falls back gracefully if Redis is unavailable (single-node mode).
_redis_client = None
_redis_unavailable = False   # set once; stops retry flood in the sentinel loop
_redis_lock = threading.Lock()

def _get_redis():
    global _redis_client, _redis_unavailable
    if _redis_unavailable:
        return None          # already know it's gone — don't retry every poll
    with _redis_lock:
        if _redis_client is None and not _redis_unavailable:
            try:
                url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
                _redis_client = redis_lib.from_url(url, decode_responses=True, socket_connect_timeout=2)
                _redis_client.ping()
            except Exception as e:
                log.warning("redis_unavailable", extra={"event_action": "redis_connect", "event_outcome": "failure", "error_message": str(e)})
                _redis_unavailable = True
                _redis_client = None
    return _redis_client


CLAIM_TTL_SECONDS = 300  # 5 min — long enough to process any file; auto-released if node dies

def _try_claim(s3_key: str) -> bool:
    """
    Atomically claim `s3_key` for processing using Redis SET NX EX.
    Returns True if this node won the claim, False if another node already holds it.
    Falls back to True (always claim) when Redis is unavailable.
    """
    r = _get_redis()
    if r is None:
        return True  # no Redis — single-node, safe to proceed
    try:
        claim_key = f"privtrace:sentinel:claim:{s3_key}"
        return r.set(claim_key, "1", nx=True, ex=CLAIM_TTL_SECONDS) is not None
    except Exception:
        # Redis dropped mid-run: reset the client so the next _get_redis() call
        # attempts one reconnect; if that fails it sets _redis_unavailable = True
        # and logs exactly once, then stops retrying for the process lifetime.
        global _redis_client
        with _redis_lock:
            _redis_client = None
        return True  # don't block processing


def _release_claim(s3_key: str):
    """Release the claim early once durable metadata is written to S3."""
    r = _get_redis()
    if r is None:
        return
    try:
        r.delete(f"privtrace:sentinel:claim:{s3_key}")
    except Exception:
        global _redis_client
        with _redis_lock:
            _redis_client = None

# Shared Cloud Registry for the 'Zero-Click' Experience
# In a production app, this would be Redis. Here, we use a thread-safe singleton.
class CloudRegistry:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(CloudRegistry, cls).__new__(cls)
                cls._instance.queues = {} # email -> List of analyzed files
                cls._instance.processed_keys = set() # Fast-path cache; correctness is guaranteed by Redis + S3 metadata
                cls._instance.s3_key_map = {}  # file_id -> s3_key; never popped, survives queue.pop
        return cls._instance
    
    def clear(self, user_email: str = None):
        with self._lock:
            if user_email:
                if user_email in self.queues:
                    self.queues[user_email] = []
            else:
                self.queues = {}
                self.processed_keys = set()
                self.s3_key_map = {}

    def get_user_queue(self, user_email: str):
        with self._lock:
            if user_email not in self.queues:
                self.queues[user_email] = []
            return self.queues[user_email]

registry = CloudRegistry()

def start_s3_sentinel():
    """
    Background worker that simulates an S3 Event Trigger (Lambda).
    """
    storage = StorageService()
    log.info("sentinel_started", extra={"event_action": "sentinel_start", "event_outcome": "success"})

    while True:
        try:
            # 1. Peek into the S3 'uploads' folder
            files = storage.list_s3_files(prefix="uploads/")
            
            for s3_key in files:
                if s3_key in registry.processed_keys or s3_key.endswith("/"):
                    continue

                # --- Distributed atomic claim (multi-node safe) ---
                # Redis SET NX EX: only ONE node wins; the rest skip immediately.
                # No Redis? Falls back to single-node mode (always claims).
                if not _try_claim(s3_key):
                    continue  # another sentinel node is already processing this key

                # Durable restart-safe guard: check S3 metadata to decide what to do.
                #
                # | detected-language | redacted-key | Action                          |
                # |-------------------|--------------|----------------------------------|
                # | blank             | (any)        | First time seen — analyze it    |
                # | set               | blank        | Analyzed but not yet redacted   |
                #                                     → re-queue for human review       |
                # | set               | non-blank    | Already finalized — skip        |
                try:
                    head = storage.s3.head_object(Bucket=storage.bucket_name, Key=s3_key)
                    meta = head.get("Metadata", {})
                    detected_lang = meta.get("detected-language", "")
                    redacted_key  = meta.get("redacted-key", "")

                    if detected_lang and redacted_key:
                        # Already fully processed and redacted — nothing for the user to do.
                        registry.processed_keys.add(s3_key)
                        _release_claim(s3_key)
                        continue

                    if detected_lang and not redacted_key:
                        # Previously analyzed (lang + pii stored) but redaction was never
                        # finalised (e.g. backend restarted before user clicked Finalize).
                        # Re-queue using the stored metadata so we skip the expensive
                        # OCR + AI step.
                        stored_pii_count = int(meta.get("pii-entity-count", "0") or "0")
                        log.info("s3_requeue_pending_redaction", extra={
                            "event_action": "s3_requeue", "s3_key": s3_key,
                            "stored_pii_count": stored_pii_count,
                        })
                        # Re-download and re-analyze so the frontend gets full text + pii_map
                        # (the heavy metadata values are not stored in S3, only counts).
                        # Fall through to the normal download + analyze path below.
                except Exception:
                    pass  # head_object failed (permissions, missing) — attempt processing
                
                log.info("s3_document_detected", extra={"event_action": "s3_document_detected", "s3_key": s3_key})
                
                # 2. AUTO-INJEST: Download to local vault
                file_id = str(uuid.uuid4())
                filename = os.path.basename(s3_key)
                local_path = os.path.join("temp_vault", f"{file_id}_{filename}")
                
                if storage.download_from_s3(s3_key, local_path):
                    # 3. AUTO-ANALYZE: Run OCR + AI Scan
                    log.info("s3_auto_analysis_started", extra={"event_action": "file_analysis_start", "file_name": filename})
                    extraction = ExtractionService.extract_text_from_file(local_path)
                    
                    text = extraction["text"] if isinstance(extraction, dict) else str(extraction)
                    coords = extraction["coords"] if isinstance(extraction, dict) else []
                    
                    detected_langs = RedactionService.detect_language(text)
                    analysis_results = RedactionService.analyze_text(text)  # uses auto-detect internally
                    pii_map = RedactionService.get_pii_map(text, analysis_results)

                    # Tag the original S3 object with the detected language metadata.
                    # 'redacted-key' is empty until the user finalizes redaction.
                    try:
                        storage.s3.copy_object(
                            Bucket=storage.bucket_name,
                            CopySource={"Bucket": storage.bucket_name, "Key": s3_key},
                            Key=s3_key,
                            Metadata={
                                "detected-language": ",".join(detected_langs),
                                "pii-entity-count": str(len(pii_map)),
                                "redacted-key": "",
                            },
                            MetadataDirective="REPLACE",
                        )
                    except Exception as meta_err:
                        log.warning("s3_metadata_write_failed", extra={"event_action": "s3_metadata_write", "event_outcome": "failure", "s3_key": s3_key, "error_message": str(meta_err)})

                    # Parse user email from S3 key (e.g., uploads/jhalak@email.com/file.pdf)
                    parts = s3_key.split('/')
                    user_email = "default"
                    if len(parts) >= 3 and '@' in parts[1]:
                        user_email = parts[1]

                    # 4. REGISTRY: Add to the 'Cloud Forge' Feed
                    registry.s3_key_map[file_id] = s3_key  # durable lookup for redact endpoint
                    registry.get_user_queue(user_email).append({
                        "id": file_id,
                        "filename": filename,
                        "s3_key": s3_key,
                        "text": text,
                        "pii_map": pii_map,
                        "coords": coords,
                        "detected_language": ",".join(detected_langs),
                        "status": "Ready for Review"
                    })
                    registry.processed_keys.add(s3_key)
                    # S3 metadata is now durable — release Redis claim early so the slot
                    # is freed for other keys rather than holding it for the full TTL.
                    _release_claim(s3_key)
                    log.info("s3_analysis_complete", extra={"event_action": "file_analysis_complete", "event_outcome": "success", "file_name": filename})

        except Exception as e:
            log.error("sentinel_loop_error", extra={"event_action": "sentinel_loop", "event_outcome": "failure"}, exc_info=True)

        time.sleep(8) # Poll every 8 seconds for the demo

if __name__ == "__main__":
    # Test run
    start_s3_sentinel()
