def citation_key(item: dict) -> str:
    """One compact source label per document."""
    return item["filename"]


def unique_citations(results: list[dict]) -> list[dict]:
    seen: set[str] = set()
    citations: list[dict] = []
    for item in results:
        key = citation_key(item)
        if key not in seen:
            seen.add(key)
            citations.append(
                {
                    "filename": key,
                    "page_number": item["page_number"],
                    "snippet": item["text"][:260],
                    # Full-document mode is intentionally not ranked, so it
                    # has no semantic relevance score.
                    "score": item.get("score"),
                }
            )
    return citations
