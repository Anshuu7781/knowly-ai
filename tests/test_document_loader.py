import tempfile
import unittest
from pathlib import Path

from src.document_processing.document_loader import SUPPORTED_EXTENSIONS, extract_document


class DocumentLoaderTests(unittest.TestCase):
    def test_supports_common_document_extensions(self):
        self.assertEqual(SUPPORTED_EXTENSIONS, {".pdf", ".docx", ".txt", ".md"})

    def test_extracts_utf8_text_file(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "notes.txt"
            file_path.write_text("Knowly can index text files.", encoding="utf-8")
            pages = extract_document(file_path)
        self.assertEqual(pages[0].page_number, 1)
        self.assertEqual(pages[0].text, "Knowly can index text files.")


if __name__ == "__main__":
    unittest.main()
