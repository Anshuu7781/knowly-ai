import unittest
from src.rag.citations import unique_citations


class CitationTests(unittest.TestCase):
    def test_deduplicates_one_document_across_pages(self):
        sources = [{"filename": "notes.pdf", "page_number": 2, "text": "First", "score": .8}, {"filename": "notes.pdf", "page_number": 8, "text": "Second", "score": .7}]
        self.assertEqual(len(unique_citations(sources)), 1)


if __name__ == "__main__":
    unittest.main()
