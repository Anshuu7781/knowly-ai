"""PDF validation, storage, and extraction with page-level provenance."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import fitz


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


def document_fingerprint(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def extract_pages(pdf_path: Path) -> list[PageText]:
    """Extract readable text while retaining the human-visible page number."""
    try:
        with fitz.open(pdf_path) as document:
            if document.page_count == 0:
                raise ValueError("This PDF has no pages.")
            pages = [
                PageText(page_number=index + 1, text=page.get_text("text").strip())
                for index, page in enumerate(document)
            ]
    except fitz.FileDataError as exc:
        raise ValueError("The uploaded file is not a readable PDF.") from exc

    if not any(page.text for page in pages):
        raise ValueError("No selectable text was found. This may be a scanned PDF; OCR is not available yet.")
    return pages
