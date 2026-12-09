import unittest
from unittest.mock import patch

from src.vector_database.faiss_store import FaissStore


class FullDocumentChatTests(unittest.TestCase):
    @patch.object(FaissStore, "_load_metadata")
    def test_returns_selected_document_in_page_and_chunk_order(self, load_metadata):
        load_metadata.return_value = [
            {"document_id": "doc-1", "page_number": 2, "chunk_number": 0, "text": "second page"},
            {"document_id": "doc-2", "page_number": 1, "chunk_number": 0, "text": "other file"},
            {"document_id": "doc-1", "page_number": 1, "chunk_number": 1, "text": "first page, second chunk"},
            {"document_id": "doc-1", "page_number": 1, "chunk_number": 0, "text": "first page"},
        ]
        chunks = FaissStore("test").all_for_document("doc-1")
        self.assertEqual([chunk["text"] for chunk in chunks], ["first page", "first page, second chunk", "second page"])


if __name__ == "__main__":
    unittest.main()
