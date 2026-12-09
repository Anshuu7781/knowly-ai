"""Persisted FAISS index paired with JSON metadata."""
from pathlib import Path
import json
import numpy as np
from config import VECTOR_DIR


class FaissStore:
    def __init__(self, collection_id: str = "library") -> None:
        self.collection_id = collection_id
        self.index_path = VECTOR_DIR / f"{collection_id}.faiss"
        self.metadata_path = VECTOR_DIR / f"{collection_id}.json"

    def add(self, vectors: np.ndarray, metadata: list[dict]) -> None:
        import faiss
        if len(vectors) != len(metadata):
            raise ValueError("Every vector needs matching metadata.")
        if not len(vectors):
            return
        if self.index_path.exists():
            index = faiss.read_index(str(self.index_path))
            existing = self._load_metadata()
            if index.d != vectors.shape[1]:
                raise ValueError("Embedding dimensions do not match the existing library.")
        else:
            index = faiss.IndexFlatIP(vectors.shape[1])
            existing = []
        index.add(np.ascontiguousarray(vectors, dtype="float32"))
        faiss.write_index(index, str(self.index_path))
        self.metadata_path.write_text(json.dumps(existing + metadata, ensure_ascii=False), encoding="utf-8")

    def search(self, query_vector: np.ndarray, limit: int = 4, document_id: str | None = None) -> list[dict]:
        import faiss
        if not self.index_path.exists():
            return []
        index = faiss.read_index(str(self.index_path))
        # Metadata filtering is not native to IndexFlatIP. Search the session
        # library first, then retain only the selected document when requested.
        candidate_count = index.ntotal if document_id else min(limit, index.ntotal)
        scores, positions = index.search(
            np.ascontiguousarray(query_vector.reshape(1, -1), dtype="float32"), candidate_count
        )
        metadata = self._load_metadata()
        results = [
            {**metadata[position], "score": float(score)}
            for score, position in zip(scores[0], positions[0])
            if position >= 0 and (document_id is None or metadata[position]["document_id"] == document_id)
        ]
        return results[:limit]

    def all_for_document(self, document_id: str) -> list[dict]:
        """Return one document's chunks in reading order for full-document chat."""
        metadata = self._load_metadata()
        chunks = [item for item in metadata if item["document_id"] == document_id]
        return sorted(
            chunks,
            key=lambda item: (item["page_number"], item.get("chunk_number", 0)),
        )

    def _load_metadata(self) -> list[dict]:
        return json.loads(self.metadata_path.read_text(encoding="utf-8")) if self.metadata_path.exists() else []
