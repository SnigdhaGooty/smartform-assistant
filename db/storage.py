import sqlite3
import json
from datetime import datetime

DB_PATH = "smartform.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            submitted_at TEXT,
            form_data TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_form(session_id, form_data):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO responses (session_id, submitted_at, form_data) VALUES (?, ?, ?)",
        (session_id, datetime.now().isoformat(), json.dumps(form_data))
    )
    conn.commit()
    conn.close()
    print(f"Form saved to database with session ID: {session_id}")

def get_form(session_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM responses WHERE session_id = ?", (session_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return {
            "id": row[0],
            "session_id": row[1],
            "submitted_at": row[2],
            "form_data": json.loads(row[3])
        }
    return None