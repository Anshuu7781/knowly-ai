import unittest
from unittest.mock import patch

from src.rag.pipeline import answer_question


class SessionIsolationTests(unittest.TestCase):
    @patch("src.rag.pipeline.retrieve")
    def test_answer_only_retrieves_from_its_session(self, retrieve):
        retrieve.return_value = []
        answer_question("What is in my document?", "a" * 32)
        retrieve.assert_called_once_with("What is in my document?", "a" * 32, document_id=None)

    @patch("src.rag.pipeline.retrieve")
    def test_answer_can_be_scoped_to_one_document(self, retrieve):
        retrieve.return_value = []
        answer_question("What is in this document?", "a" * 32, "document-123")
        retrieve.assert_called_once_with("What is in this document?", "a" * 32, document_id="document-123")


if __name__ == "__main__":
    unittest.main()
