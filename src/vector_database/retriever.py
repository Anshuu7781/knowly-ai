from src.embeddings.embedding_model import embed_texts
from .faiss_store import FaissStore


def retrieve(question: str, limit: int = 4) -> list[dict]:
    return FaissStore().search(embed_texts([question])[0], limit)
