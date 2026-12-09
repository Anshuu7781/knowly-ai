"""PDF validation, storage, and extraction with page-level provenance."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
from io import BytesIO
import fitz

OCR_PAGE_LIMIT = 30
OCR_SCALE = 2


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


def document_fingerprint(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def extract_pages(pdf_path: Path) -> list[PageText]:
    """Extract selectable text and OCR image-only pages with page provenance."""
    try:
        with fitz.open(pdf_path) as document:
            if document.page_count == 0:
                raise ValueError("This PDF has no pages.")
            pages: list[PageText] = []
            ocr_page_count = 0
            for index, page in enumerate(document):
                text = page.get_text("text").strip()
                if not text:
                    ocr_page_count += 1
                    if ocr_page_count > OCR_PAGE_LIMIT:
                        raise ValueError(
                            f"This scanned PDF has more than {OCR_PAGE_LIMIT} pages requiring OCR. "
                            "Split it into smaller files and try again."
                        )
                    text = _ocr_page(page, index + 1)
                pages.append(PageText(page_number=index + 1, text=text))
    except fitz.FileDataError as exc:
        raise ValueError("The uploaded file is not a readable PDF.") from exc

    if not any(page.text for page in pages):
        raise ValueError("No readable text was found. The scan may be too blurry or low contrast for OCR.")
    return pages


def _ocr_page(page: fitz.Page, page_number: int) -> str:
    """Render one scanned page and return OCR text without persisting an image."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise ValueError("OCR support is unavailable. Install the app OCR dependencies and restart it.") from exc

    try:
        pixmap = page.get_pixmap(matrix=fitz.Matrix(OCR_SCALE, OCR_SCALE), colorspace=fitz.csGRAY, alpha=False)
        with Image.open(BytesIO(pixmap.tobytes("png"))) as image:
            return pytesseract.image_to_string(
                image, lang="eng", config="--oem 3 --psm 3", timeout=60
            ).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise ValueError("OCR engine is not installed on this server. Contact the app owner.") from exc
    except pytesseract.TesseractError as exc:
        raise ValueError(f"OCR could not read page {page_number}. Try a clearer scan.") from exc
    except RuntimeError as exc:
        raise ValueError(f"OCR timed out while reading page {page_number}.") from exc
