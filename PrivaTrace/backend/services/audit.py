import sqlite3
import os
import datetime
from typing import List, Dict, Any

AUDIT_DB_PATH = os.getenv("AUDIT_DB_PATH", "audit.db")

class AuditService:
    def __init__(self, db_path: str = AUDIT_DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_email TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    action TEXT NOT NULL,
                    target_object TEXT,
                    outcome TEXT NOT NULL
                )
            """)
            # Create an index to quickly fetch logs by user
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_email ON audit_logs(user_email)")
            conn.commit()

    def log_event(self, user_email: str, action: str, target_object: str = None, outcome: str = "SUCCESS"):
        """
        Record a privacy or security event.
        NEVER pass sensitive PII or data contents here.
        """
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_logs (user_email, timestamp, action, target_object, outcome)
                VALUES (?, ?, ?, ?, ?)
            """, (user_email, timestamp, action, target_object, outcome))
            conn.commit()

    def get_user_history(self, user_email: str, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Fetch the audit history for a specific user.
        """
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT timestamp, action, target_object, outcome 
                FROM audit_logs 
                WHERE user_email = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (user_email, limit))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
