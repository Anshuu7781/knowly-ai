# Knowly AI

> Upload a document. Ask a question. Get a grounded answer.

Knowly AI is a document-chat application that turns personal files into a searchable knowledge library. Upload a supported file, select it, and ask questions in natural language. Knowly extracts the text, prepares it for retrieval, and uses Gemini to create answers grounded in the selected document.

![Knowly AI upload and chat interface](assets/screenshots/knowly-ai-home.png)

## What you can do

- Upload PDF, Word, text, and Markdown files up to 20 MB.
- Ask questions about one selected document using its complete extracted text.
- Search across all uploaded documents when you choose **All documents**.
- Read scanned English PDFs with automatic OCR support.
- See the document name that supports each answer.

## How it works

```text
Upload file → Extract text / OCR → Chunk and embed → Store in FAISS → Ask a question → Gemini answer
```

When one document is selected, Knowly sends its full extracted text to Gemini for the answer. In **All documents** mode, Knowly uses semantic search to find the most relevant passages across the library before generating an answer.

## Technology

| Area | Tools |
| --- | --- |
| Interface | Streamlit |
| Document extraction | PyMuPDF, python-docx |
| OCR for scanned PDFs | Tesseract, pytesseract, Pillow |
| Embeddings | Sentence Transformers |
| Similarity search | FAISS |
| Generative AI | Gemini API |
| Local metadata and chat history | SQLite |

## Run locally

### 1. Create an environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 2. Configure Gemini

Copy `.env.example` to `.env` and add your key:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 3. Start Knowly

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL displayed by Streamlit, usually `http://localhost:8501`.

## Using scanned PDFs

Knowly first uses normal PDF text extraction. If a page is image-only, it automatically falls back to English OCR. To keep the public app responsive, OCR is limited to 30 scanned pages per PDF. Clear, high-resolution scans work best.

For Streamlit Community Cloud, `packages.txt` installs the Tesseract engine during deployment.

## Project structure

```text
app.py                         # Single-page Streamlit experience
src/document_processing/       # PDF, DOCX, TXT, MD extraction and OCR
src/embeddings/                # Embedding model integration
src/vector_database/           # FAISS index and retrieval
src/rag/                       # Context construction and citations
src/llm/                       # Gemini client and prompts
src/database/                  # SQLite document and message metadata
tests/                         # Unit tests
```

## Privacy and deployment notes

- A browser session receives an isolated temporary library, chat history, and FAISS index.
- Files and indexes on Streamlit Community Cloud are temporary and can be removed when the app restarts.
- Retrieved document text is sent to Gemini to generate answers.
- Do not upload highly sensitive information to a public demo. A production release should add user authentication, durable per-user cloud storage, and a managed database.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Roadmap

- Document deletion and library management
- Multi-language OCR
- Conversation-level document filtering
- User accounts and persistent cloud storage
- Study tools: summaries, flashcards, and MCQ generation

---

Built as a personal knowledge assistant project using Python, Streamlit, FAISS, Sentence Transformers, Tesseract OCR, and Gemini.
