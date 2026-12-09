def citation_key(item: dict) -> tuple[str, int]:
    return item["filename"], item["page_number"]


def unique_citations(results: list[dict]) -> list[dict]:
    seen: set[tuple[str, int]] = set()
    citations: list[dict] = []
    for item in results:
        key = citation_key(item)
        if key not in seen:
            seen.add(key)
            citations.append({"filename": key[0], "page_number": key[1], "snippet": item["text"][:260], "score": item["score"]})
    return citations
