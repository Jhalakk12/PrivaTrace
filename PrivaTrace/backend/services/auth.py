import os
import firebase_admin
from firebase_admin import credentials, auth
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from logger import get_logger

log = get_logger(__name__)

# Security scheme forBearer Token
security = HTTPBearer()

# Initialize Firebase Admin
SERVICE_ACCOUNT_PATH = os.path.join(os.path.dirname(__file__), "..", "firebase-service-account.json")

if os.path.exists(SERVICE_ACCOUNT_PATH):
    try:
        cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
        firebase_admin.initialize_app(cred)
        log.info("firebase_admin_initialized", extra={"event_action": "auth_init", "event_outcome": "success"})
    except Exception as e:
        log.error("firebase_admin_init_failed", extra={"event_action": "auth_init", "event_outcome": "failure", "error": str(e)})
else:
    log.warning("firebase_service_account_missing", extra={"event_action": "auth_init", "event_outcome": "failure", "path": SERVICE_ACCOUNT_PATH})

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Dependency to verify Firebase ID tokens.
    Extracts the token from Authorization: Bearer <token>
    """
    token = credentials.credentials
    try:
        # Verify the ID token sent by the frontend
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        log.warning("auth_token_verification_failed", extra={
            "event_action": "auth_verify", 
            "event_outcome": "failure", 
            "error_message": str(e)
        })
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

def optional_user(request: Request):
    """
    Optional auth dependency - doesn't raise error if token is missing
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.split(" ")[1]
    try:
        return auth.verify_id_token(token)
    except:
        return None
