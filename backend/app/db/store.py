import os
import sqlite3
import time

# Kalıcı SQLite deposu: restart'ta belgeler kaybolmaz.
_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "deainac.db")
_DB_PATH = os.path.normpath(_DB_PATH)


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS documents ("
            "id TEXT PRIMARY KEY, title TEXT, author TEXT, file_name TEXT, "
            "content_text TEXT, word_count INTEGER, status TEXT, created_at REAL)"
        )


_init_db()


def add_document(rec: dict) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO documents (id, title, author, file_name, content_text, word_count, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (rec["id"], rec.get("title"), rec.get("author"), rec.get("file_name"),
             rec.get("content_text", ""), rec.get("word_count", 0), rec.get("status", "işleniyor"), time.time()),
        )


def get_document(doc_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return dict(row) if row else None


def update_status(doc_id: str, status: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE documents SET status = ? WHERE id = ?", (status, doc_id))


def next_id() -> str:
    with _connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    return f"doc_{count + 1}"
