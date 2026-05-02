import sqlite3
import os
from datetime import datetime, timezone

def show_master_audit():
    db_path = os.path.join(os.path.dirname(__file__), "..", "backend", "audit.db")
    
    if not os.path.exists(db_path):
        print("No audit.db found yet. Perform an action in the UI first!")
        return
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT timestamp, user_email, action, target_object, outcome FROM audit_logs ORDER BY timestamp DESC")
        rows = cursor.fetchall()
        
        print("\n" + "="*90)
        print(" " * 30 + "🔒 MASTER PRIVACY AUDIT LOG 🔒")
        print("="*90)
        print(f"{'TIMESTAMP':<25} | {'USER':<25} | {'ACTION':<20} | {'TARGET'}")
        print("-" * 90)
        
        for row in rows:
            # Parse the UTC ISO format and convert to Local Time
            utc_dt = datetime.fromisoformat(row[0].replace('Z', '+00:00'))
            local_dt = utc_dt.astimezone()
            ts = local_dt.strftime("%Y-%m-%d %I:%M:%S %p")
            
            user = row[1]
            action = row[2]
            target = row[3] or "-"
            
            print(f"{ts:<25} | {user:<25} | {action:<20} | {target}")
            
        print("="*90)
        print(f"Total Logs: {len(rows)}")
        print("="*90 + "\n")
        
    except sqlite3.OperationalError as e:
        print(f"Database error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    show_master_audit()
