"""SQLite persistence for documents and chat messages."""
import sqlite3
from contextlib import contextmanager
from config import DATABASE_PATH


@contextmanager
def connection():
    database = sqlite3.connect(DATABASE_PATH)
    database.row_factory = sqlite3.Row
    try:
        yield database
        database.commit()
    finally:
        database.close()


def initialise_database() -> None:
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY, filename TEXT NOT NULL, file_path TEXT NOT NULL,
            page_count INTEGER NOT NULL, chunk_count INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, content TEXT NOT NULL,
            citations_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)


def add_document(document_id: str, filename: str, file_path: str, page_count: int, chunk_count: int) -> None:
    with connection() as db:
        db.execute("INSERT INTO documents(id, filename, file_path, page_count, chunk_count) VALUES (?, ?, ?, ?, ?)",
                   (document_id, filename, file_path, page_count, chunk_count))


def list_documents() -> list[dict]:
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM documents ORDER BY created_at DESC")]


def add_message(role: str, content: str, citations_json: str = "[]") -> None:
    with connection() as db:
        db.execute("INSERT INTO messages(role, content, citations_json) VALUES (?, ?, ?)", (role, content, citations_json))


def list_messages() -> list[dict]:
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM messages ORDER BY id")]
