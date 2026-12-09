import unittest
from unittest.mock import patch

from src.rag.pipeline import answer_question


class SessionIsolationTests(unittest.TestCase):
    @patch("src.rag.pipeline.retrieve")
    def test_answer_only_retrieves_from_its_session(self, retrieve):
        retrieve.return_value = []
        answer_question("What is in my document?", "a" * 32)
        retrieve.assert_called_once_with("What is in my document?", "a" * 32, document_id=None)

    @patch("src.rag.pipeline.retrieve_document")
    def test_selected_document_sends_every_chunk_to_the_model(self, retrieve_document):
        retrieve_document.return_value = []
        answer_question("What is in this document?", "a" * 32, "document-123")
        retrieve_document.assert_called_once_with("a" * 32, "document-123")


if __name__ == "__main__":
    unittest.main()
