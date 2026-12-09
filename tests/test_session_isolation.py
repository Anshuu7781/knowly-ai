import unittest
from unittest.mock import patch

from src.rag.pipeline import answer_question


class SessionIsolationTests(unittest.TestCase):
    @patch("src.rag.pipeline.retrieve")
    def test_answer_only_retrieves_from_its_session(self, retrieve):
        retrieve.return_value = []
        answer_question("What is in my document?", "a" * 32)
        retrieve.assert_called_once_with("What is in my document?", "a" * 32)


if __name__ == "__main__":
    unittest.main()
