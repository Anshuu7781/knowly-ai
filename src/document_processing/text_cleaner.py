import re


def clean_text(text: str) -> str:
    """Normalize extraction noise without changing the document's meaning."""
    return re.sub(r"\s+", " ", text).strip()
