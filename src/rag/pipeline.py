import json
from src.vector_database.retriever import retrieve
from src.llm.gemini_client import generate
from src.llm.prompts import build_prompt
from .citations import unique_citations


def answer_question(question: str, scope_id: str, document_id: str | None = None) -> tuple[str, list[dict]]:
    results = retrieve(question, scope_id, document_id=document_id)
    if not results:
        return "I don't have any indexed document content yet. Upload a PDF first.", []
    context = "\n\n".join(
        f"[{index}] {item['filename']} — page {item['page_number']}:\n{item['text']}"
        for index, item in enumerate(results, start=1)
    )
    citations = unique_citations(results)
    return generate(build_prompt(question, context)), citations


def citations_json(citations: list[dict]) -> str:
    return json.dumps(citations)
