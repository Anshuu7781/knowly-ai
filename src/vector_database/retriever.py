from src.embeddings.embedding_model import embed_texts
from .faiss_store import FaissStore


def retrieve(question: str, scope_id: str, limit: int = 4, document_id: str | None = None) -> list[dict]:
    return FaissStore(scope_id).search(embed_texts([question])[0], limit, document_id)


def retrieve_document(scope_id: str, document_id: str) -> list[dict]:
    """Retrieve every chunk when the visitor selected one document."""
    return FaissStore(scope_id).all_for_document(document_id)
