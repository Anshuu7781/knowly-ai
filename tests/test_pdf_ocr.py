import unittest
from unittest.mock import MagicMock, patch

from src.document_processing.pdf_loader import OCR_PAGE_LIMIT, _ocr_page


class PdfOcrTests(unittest.TestCase):
    @patch("pytesseract.image_to_string", return_value="  Scanned text  ")
    def test_ocr_strips_extracted_text(self, image_to_string):
        page = MagicMock()
        page.get_pixmap.return_value.tobytes.return_value = b"not-a-real-png"
        with patch("PIL.Image.open") as open_image:
            open_image.return_value.__enter__.return_value = MagicMock()
            self.assertEqual(_ocr_page(page, 1), "Scanned text")
        image_to_string.assert_called_once()

    def test_ocr_limit_is_reasonable_for_public_deployment(self):
        self.assertEqual(OCR_PAGE_LIMIT, 30)


if __name__ == "__main__":
    unittest.main()
