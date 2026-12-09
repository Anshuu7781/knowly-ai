import unittest
from src.document_processing.chunking import chunk_pages
from src.document_processing.pdf_loader import PageText


class ChunkingTests(unittest.TestCase):
    def test_chunks_keep_page_metadata(self):
        chunks = chunk_pages([PageText(3, "A useful sentence. " * 100)], chunk_size=100, overlap=20)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(chunk.page_number == 3 for chunk in chunks))

    def test_rejects_invalid_overlap(self):
        with self.assertRaises(ValueError):
            chunk_pages([PageText(1, "text")], chunk_size=50, overlap=50)


if __name__ == "__main__":
    unittest.main()
