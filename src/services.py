"""Application use-cases that coordinate ingestion and RAG."""
from pathlib import Path
import re
from config import UPLOAD_DIR
from src.database.db import add_document
from src.document_processing.pdf_loader import document_fingerprint, extract_pages
from src.document_processing.chunking import chunk_pages
from src.embeddings.embedding_model import embed_texts
from src.vector_database.faiss_store import FaissStore


def ingest_pdf(filename: str, contents: bytes, scope_id: str) -> dict:
    """Index a PDF inside one browser session's isolated library."""
    if not re.fullmatch(r"[a-f0-9]{32}", scope_id):
        raise ValueError("Invalid document session. Refresh the page and try again.")
    document_id = f"{scope_id}_{document_fingerprint(contents)}"
    safe_name = Path(filename).name
    pdf_path = UPLOAD_DIR / f"{document_id}_{safe_name}"
    if pdf_path.exists():
        raise ValueError("This exact file has already been uploaded.")
    pdf_path.write_bytes(contents)
    try:
        pages = extract_pages(pdf_path)
        chunks = chunk_pages(pages)
        if not chunks:
            raise ValueError("No usable text chunks were created from this PDF.")
        vectors = embed_texts([chunk.text for chunk in chunks])
        metadata = [{"document_id": document_id, "filename": safe_name, "page_number": chunk.page_number, "text": chunk.text} for chunk in chunks]
        FaissStore(scope_id).add(vectors, metadata)
        add_document(document_id, safe_name, str(pdf_path), len(pages), len(chunks), scope_id)
        return {"filename": safe_name, "pages": len(pages), "chunks": len(chunks)}
    except Exception:
        pdf_path.unlink(missing_ok=True)
        raise
