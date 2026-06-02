import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(os.getenv("HELOS_CONTEXT_DB", "ili_context.db"))

def _init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS context_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            json_data TEXT NOT NULL,
            created_at TEXT NOT NULL,
            checksum TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operation TEXT NOT NULL,
            agent_id TEXT,
            timestamp TEXT NOT NULL,
            details TEXT
        )
        """
    )
    conn.commit()
    return conn

def save_snapshot(data: dict, operation: str = "save", agent_id: str | None = None, details: str | None = None) -> int:
    """Serialize a context dict to the SQLite store and write an audit entry.

    Returns the row id of the inserted snapshot.
    """
    conn = _init_db()
    cur = conn.cursor()
    json_str = json.dumps(data, separators=(",", ":"))
    checksum = str(abs(hash(json_str)))
    ts = datetime.utcnow().isoformat()
    cur.execute(
        "INSERT INTO context_snapshots (json_data, created_at, checksum) VALUES (?, ?, ?)",
        (json_str, ts, checksum),
    )
    snapshot_id = cur.lastrowid
    cur.execute(
        "INSERT INTO audit_log (operation, agent_id, timestamp, details) VALUES (?, ?, ?, ?)",
        (operation, agent_id, ts, details),
    )
    conn.commit()
    conn.close()
    return snapshot_id

def load_latest_snapshot() -> dict | None:
    conn = _init_db()
    cur = conn.cursor()
    cur.execute("SELECT json_data FROM context_snapshots ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    conn.close()
    if row:
        return json.loads(row[0])
    return None
