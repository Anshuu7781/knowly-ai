# Knowly AI

A local-first personal knowledge assistant for chatting with PDF, Word, text, and Markdown documents. It extracts text, builds semantic embeddings with Sentence Transformers + FAISS, and generates source-grounded Gemini answers with citations.

## Quick start

1. Install Python 3.11 or 3.12, then create and activate a virtual environment: `py -3.12 -m venv .venv`
2. Install dependencies: `.venv\\Scripts\\pip install -r requirements.txt`
3. Copy `.env.example` to `.env`, then set `GEMINI_API_KEY`.
4. Run: `.venv\\Scripts\\streamlit run app.py`

The first upload downloads the local embedding model. Files, the vector index, and the SQLite database stay in `data/` and are ignored by Git.

`GEMINI_MODEL` defaults to `gemini-3.5-flash-lite`; you can override it in `.env` with another model available to your Gemini API project.

## MVP scope

- PDF, DOCX, TXT, and Markdown validation and text extraction
- OCR fallback for image-only PDF pages (English, up to 30 scanned pages per PDF)
- Overlapping text chunks, local embeddings, and FAISS similarity search
- Gemini answers constrained to retrieved passages
- Page-level source cards and durable local chat history
- Clear messages for empty/scanned PDFs, duplicate uploads, oversized files, absent API keys, and LLM failures
- Per-browser-session document, vector-index, and chat-history isolation for shared deployments

## Deployment privacy note

Each visitor receives an isolated temporary library, so documents and conversations are not shown to other visitors in the app. The deployed app still sends retrieved passages to Gemini to answer questions and uses temporary server storage, which may be cleared on a restart. Do not upload highly sensitive documents to a public demo. A production release needs authentication plus per-user managed storage and a database.

## Project layout

`src/document_processing` handles PDF ingestion; `src/embeddings` and `src/vector_database` perform retrieval; `src/llm` and `src/rag` produce grounded responses; `src/database` persists local state.

## Tests

Run `python -m unittest discover -s tests`.
