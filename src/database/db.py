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
            scope_id TEXT NOT NULL DEFAULT 'legacy',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, content TEXT NOT NULL,
            citations_json TEXT, scope_id TEXT NOT NULL DEFAULT 'legacy',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        # Preserve existing local databases while adding session isolation.
        _add_column_if_missing(db, "documents", "scope_id", "TEXT NOT NULL DEFAULT 'legacy'")
        _add_column_if_missing(db, "messages", "scope_id", "TEXT NOT NULL DEFAULT 'legacy'")
        db.execute("CREATE INDEX IF NOT EXISTS idx_documents_scope ON documents(scope_id)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_messages_scope ON messages(scope_id, id)")


def _add_column_if_missing(db: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def add_document(document_id: str, filename: str, file_path: str, page_count: int, chunk_count: int, scope_id: str) -> None:
    with connection() as db:
        db.execute("INSERT INTO documents(id, filename, file_path, page_count, chunk_count, scope_id) VALUES (?, ?, ?, ?, ?, ?)",
                   (document_id, filename, file_path, page_count, chunk_count, scope_id))


def list_documents(scope_id: str) -> list[dict]:
    with connection() as db:
        return [dict(row) for row in db.execute(
            "SELECT * FROM documents WHERE scope_id = ? ORDER BY created_at DESC", (scope_id,)
        )]


def add_message(role: str, content: str, scope_id: str, citations_json: str = "[]") -> None:
    with connection() as db:
        db.execute("INSERT INTO messages(role, content, citations_json, scope_id) VALUES (?, ?, ?, ?)",
                   (role, content, citations_json, scope_id))


def list_messages(scope_id: str) -> list[dict]:
    with connection() as db:
        return [dict(row) for row in db.execute(
            "SELECT * FROM messages WHERE scope_id = ? ORDER BY id", (scope_id,)
        )]
