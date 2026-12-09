"""Safe text extraction for the document formats supported by Knowly."""
from pathlib import Path

from .pdf_loader import PageText, extract_pages

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def extract_document(document_path: Path) -> list[PageText]:
    """Extract text without interpreting uploaded content as executable code."""
    extension = document_path.suffix.lower()
    if extension == ".pdf":
        return extract_pages(document_path)
    if extension == ".docx":
        return _extract_docx(document_path)
    if extension in {".txt", ".md"}:
        return _extract_plain_text(document_path)
    allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
    raise ValueError(f"Unsupported file type. Choose one of: {allowed}.")


def _extract_plain_text(document_path: Path) -> list[PageText]:
    raw_contents = document_path.read_bytes()
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            text = raw_contents.decode(encoding).strip()
            if text:
                return [PageText(page_number=1, text=text)]
        except UnicodeDecodeError:
            continue
    raise ValueError("This text file is empty or is not encoded as UTF-8/UTF-16.")


def _extract_docx(document_path: Path) -> list[PageText]:
    try:
        from docx import Document
        from docx.opc.exceptions import PackageNotFoundError

        document = Document(document_path)
    except (PackageNotFoundError, ValueError, OSError) as exc:
        raise ValueError("The uploaded Word file is not a readable .docx document.") from exc

    blocks = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))
    text = "\n".join(blocks).strip()
    if not text:
        raise ValueError("No readable text was found in this Word document.")
    # DOCX files do not expose reliable rendered page locations without a layout engine.
    return [PageText(page_number=1, text=text)]
