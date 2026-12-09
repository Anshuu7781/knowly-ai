from src.embeddings.embedding_model import embed_texts
from .faiss_store import FaissStore


def retrieve(question: str, scope_id: str, limit: int = 4, document_id: str | None = None) -> list[dict]:
    return FaissStore(scope_id).search(embed_texts([question])[0], limit, document_id)
