from dataclasses import dataclass
from .pdf_loader import PageText
from .text_cleaner import clean_text


@dataclass(frozen=True)
class Chunk:
    text: str
    page_number: int
    chunk_number: int


def chunk_pages(pages: list[PageText], chunk_size: int = 900, overlap: int = 160) -> list[Chunk]:
    """Create overlap-aware, page-scoped chunks for precise citations."""
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")
    chunks: list[Chunk] = []
    chunk_number = 0
    for page in pages:
        text = clean_text(page.text)
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start + int(chunk_size * 0.65), end)
                if boundary > start:
                    end = boundary
            segment = text[start:end].strip()
            if segment:
                chunks.append(Chunk(segment, page.page_number, chunk_number))
                chunk_number += 1
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
