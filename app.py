import json
import re
import zlib
from uuid import uuid4
from datetime import datetime
from html import escape

import streamlit as st
from config import MAX_UPLOAD_BYTES
from src.database.db import initialise_database, list_documents, add_message, list_messages
from src.services import ingest_pdf
from src.rag.pipeline import answer_question, citations_json
from src.llm.gemini_client import GeminiNotConfiguredError

st.set_page_config(page_title="Knowly AI", page_icon="🔖", layout="wide", initial_sidebar_state="expanded")
initialise_database()

PAGES = ["Dashboard", "My Documents", "Chat with AI"]
SPINE_COLOURS = ["#1f4f52", "#7b5a2b", "#3c4f73", "#56653a", "#5d3f5e", "#7a3b34"]
SUGGESTIONS = [
    "Summarise the main points",
    "What are the key dates and figures?",
    "List any action items or decisions",
]
LIMIT_MB = max(1, round(MAX_UPLOAD_BYTES / (1024 * 1024)))

# ----------------------------------------------------------------------------
# Styling
# Palette: night spruce #0c1a1d, shelf panel #132529, rule #284147,
#          paper #eee9dc, mist #93a9a7, highlighter #f3d34a
# Type:    Fraunces (display + spines), Newsreader (reading), Hanken Grotesk (UI)
# ----------------------------------------------------------------------------
STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600&family=Hanken+Grotesk:wght@400;500;600&family=Newsreader:opsz,wght@6..72,400;6..72,500&display=swap');

:root {
    --bg: #0c1a1d;
    --side: #09151a;
    --panel: #132529;
    --panel-2: #183036;
    --line: #284147;
    --text: #eee9dc;
    --muted: #93a9a7;
    --hl: #f3d34a;
    --hl-ink: #1a1704;
    --display: 'Fraunces', Georgia, 'Times New Roman', serif;
    --reading: 'Newsreader', Georgia, serif;
    --ui: 'Hanken Grotesk', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

html, body, .stApp { background: var(--bg); color: var(--text); font-family: var(--ui); }
::selection { background: var(--hl); color: var(--hl-ink); }
#MainMenu, footer, .stDeployButton { visibility: hidden; display: none; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1040px; padding: 2.4rem 2rem 6rem; }
[data-testid="stMarkdownContainer"] p, .stApp label { color: var(--text); }
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted); }
button:focus-visible, textarea:focus-visible, input:focus-visible, a:focus-visible {
    outline: 2px solid var(--hl); outline-offset: 2px;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: var(--side); border-right: 1px solid var(--line); }
.brand { display: flex; align-items: center; gap: .65rem; padding: .4rem .3rem 1.1rem; }
.brand-mark { width: 15px; height: 24px; background: var(--hl);
    clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 76%, 0 100%); }
.brand-name { font-family: var(--display); font-size: 1.55rem; font-weight: 600; letter-spacing: -.02em; }
.brand-tag { color: var(--muted); font-size: .86rem; padding: 0 .3rem 1.2rem; margin-top: -.9rem; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: .15rem; }
[data-testid="stSidebar"] [role="radiogroup"] label { width: 100%; padding: .6rem .85rem; border-radius: 10px; cursor: pointer; }
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none; }
[data-testid="stSidebar"] [role="radiogroup"] label p { font-weight: 500; font-size: .98rem; color: var(--muted); }
[data-testid="stSidebar"] [role="radiogroup"] label:hover p { color: var(--text); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: var(--panel-2); box-shadow: inset 3px 0 0 var(--hl); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: var(--text); }
.side-note { color: var(--muted); font-size: .86rem; line-height: 1.5; padding: 0 .3rem; }
.side-note b { color: var(--text); font-weight: 600; }

/* ---------- Headings ---------- */
.hero { padding: 1.6rem 0 .6rem; max-width: 780px; }
.hero h1, .page-head h1 { font-family: var(--display); font-weight: 600; color: var(--text);
    letter-spacing: -.025em; padding: 0; margin: 0; font-optical-sizing: auto; }
.hero h1 { font-size: clamp(2.4rem, 5.4vw, 4rem); line-height: 1.04; margin-bottom: 1.1rem; }
.hero p { color: var(--muted); font-size: 1.15rem; line-height: 1.55; max-width: 34em; margin: 0; }
.page-head { padding: .4rem 0 1.4rem; }
.page-head h1 { font-size: 2.5rem; line-height: 1.1; }
.page-head p { color: var(--muted); font-size: 1.03rem; margin: .55rem 0 0; max-width: 40em; }
.section-title { font-family: var(--display); font-size: 1.5rem; font-weight: 600; letter-spacing: -.01em;
    margin: 2.2rem 0 1rem; color: var(--text); }
.tally { font-size: 1.05rem; color: var(--muted); margin: .4rem 0 1.2rem; }
.tally b { font-family: var(--display); font-size: 1.25rem; font-weight: 600; color: var(--text); }

/* ---------- Bookshelf ---------- */
.shelf { display: flex; align-items: flex-end; gap: 6px; padding: 14px 18px 0; overflow-x: auto;
    border-bottom: 10px solid #1e3a3f; border-radius: 6px 6px 3px 3px;
    background: linear-gradient(180deg, transparent 0%, rgba(19, 37, 41, .7) 100%); }
.spine { flex: 0 0 auto; width: 46px; height: var(--h); background: var(--c); border-top: 4px solid rgba(243, 211, 74, .6);
    border-radius: 4px 4px 0 0; display: flex; flex-direction: column; align-items: center; justify-content: space-between;
    padding: .75rem 0 .65rem; color: #f6f1e3;
    box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .07), inset 7px 0 9px -7px rgba(0, 0, 0, .45);
    transition: transform .15s ease; }
.spine:hover { transform: translateY(-8px); }
.spine-title { writing-mode: vertical-rl; font-family: var(--display); font-size: .93rem; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; max-height: calc(var(--h) - 62px); }
.spine-pages { font-size: .72rem; opacity: .78; }
.shelf-empty { border: 1.5px dashed var(--line); border-radius: 14px; padding: 2.2rem 1.6rem; background: rgba(19, 37, 41, .5); }
.shelf-empty b { font-family: var(--display); font-size: 1.25rem; font-weight: 600; display: block; margin-bottom: .3rem; }
.shelf-empty span { color: var(--muted); }
.shelf-more { color: var(--muted); font-size: .9rem; margin-top: .8rem; }

/* ---------- How it works ---------- */
.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.6rem; }
.step { border-top: 1px solid var(--line); padding-top: .9rem; }
.step-n { font-family: var(--display); font-size: 1.6rem; color: var(--hl); line-height: 1; }
.step-t { font-weight: 600; margin: .55rem 0 .25rem; }
.step-d { color: var(--muted); font-size: .94rem; line-height: 1.5; }

/* ---------- Library rows ---------- */
.lib-head, .lib-row { display: grid; grid-template-columns: 10px minmax(0, 1fr) 80px 100px 120px; gap: 1rem; align-items: center; }
.lib-head { color: var(--muted); font-size: .82rem; padding: 0 .2rem .55rem; border-bottom: 1px solid var(--line); }
.lib-row { padding: .85rem .2rem; border-bottom: 1px solid rgba(40, 65, 71, .6); }
.lib-swatch { width: 10px; height: 34px; border-radius: 2px; }
.lib-name { font-family: var(--display); font-size: 1.08rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lib-num, .lib-date { color: var(--muted); font-size: .94rem; }
.lib-num { text-align: right; }

/* ---------- Chat ---------- */
[data-testid="stChatMessage"] { background: transparent; padding: .9rem 0; }
[data-testid="stChatMessage"]:has([data-testid*="user" i]) { background: var(--panel); border-radius: 14px; padding: .9rem 1.1rem; margin: .6rem 0; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p { font-family: var(--reading); font-size: 1.13rem; line-height: 1.65; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: var(--bg); }
[data-testid="stChatInput"] { background: var(--panel); border: 1px solid var(--line); border-radius: 16px; }
[data-testid="stChatInput"] > div { background: transparent; }
[data-testid="stChatInput"] textarea { color: var(--text); }
[data-testid="stChatInput"]:focus-within { border-color: var(--hl); box-shadow: 0 0 0 3px rgba(243, 211, 74, .16); }
.sources-label { color: var(--muted); font-size: .86rem; margin: 1rem 0 .15rem; }
.source-name { display: inline-flex; align-items: center; margin: .45rem .45rem .1rem 0; padding: .5rem .75rem;
    background: var(--panel); border: 1px solid var(--line); border-radius: 8px; color: var(--text); font-size: .9rem; }
.slip { display: flex; margin: .5rem 0; background: var(--panel); border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
.slip-page { flex: 0 0 auto; min-width: 3.7rem; padding: .55rem .5rem; background: var(--hl); color: var(--hl-ink);
    display: flex; flex-direction: column; align-items: center; justify-content: center; font-family: var(--display); }
.slip-page small { font-family: var(--ui); font-size: .68rem; font-weight: 600; }
.slip-page strong { font-size: 1.4rem; line-height: 1.05; font-weight: 600; }
.slip-body { padding: .7rem .95rem; min-width: 0; }
.slip-file { font-weight: 600; font-size: .88rem; color: var(--text); }
.slip-text { margin-top: .25rem; color: #cfd8d4; font-size: .92rem; line-height: 1.55; }
.slip-text mark { background: rgba(243, 211, 74, .2); color: inherit; padding: .05em .15em; border-radius: 3px;
    -webkit-box-decoration-break: clone; box-decoration-break: clone; }
.empty-chat { border: 1.5px dashed var(--line); border-radius: 14px; padding: 2rem 1.6rem; margin-bottom: 1rem; background: rgba(19, 37, 41, .5); }
.empty-chat b { font-family: var(--display); font-size: 1.25rem; font-weight: 600; display: block; margin-bottom: .3rem; }
.empty-chat span { color: var(--muted); }

/* ---------- Widgets ---------- */
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: var(--hl); border: 0; color: var(--hl-ink); font-weight: 600; border-radius: 10px; padding: .55rem 1.2rem; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color: var(--hl-ink); font-weight: 600; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { background: #f8de6a; color: var(--hl-ink); }
button[kind="primary"]:disabled, button[data-testid="stBaseButton-primary"]:disabled { opacity: .4; }
button[kind="secondary"], button[data-testid="stBaseButton-secondary"] {
    background: var(--panel); border: 1px solid var(--line); border-radius: 999px; color: var(--text); }
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover { border-color: var(--hl); color: var(--text); }
[data-testid="stFileUploaderDropzone"] { background: var(--panel); border: 1.5px dashed var(--line); border-radius: 14px; }
[data-testid="stAlert"] { border-radius: 12px; }

@media (max-width: 720px) {
    .block-container { padding: 1.4rem 1rem 6rem; }
    .steps { grid-template-columns: 1fr; }
    .lib-head, .lib-row { grid-template-columns: 10px minmax(0, 1fr) 70px; }
    .lib-head > :nth-child(4), .lib-head > :nth-child(5), .lib-row > :nth-child(4), .lib-row > :nth-child(5) { display: none; }
}
@media (prefers-reduced-motion: reduce) { .spine { transition: none; } .spine:hover { transform: none; } }
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def spine_colour(filename):
    return SPINE_COLOURS[zlib.crc32(str(filename).encode("utf-8")) % len(SPINE_COLOURS)]


def pretty_date(value):
    try:
        return datetime.fromisoformat(str(value)).strftime("%d %b %Y").lstrip("0")
    except ValueError:
        return str(value)


def go(page_name):
    st.session_state["page"] = page_name


def citation_html(citation):
    return f'<span class="source-name">📄 {escape(str(citation["filename"]))}</span>'


def sources_html(citations):
    if not citations:
        return ""
    return '<div class="sources-label">Sources</div>' + "".join(citation_html(c) for c in citations)


def shelf_html(documents, limit=14):
    spines = []
    for document in documents[:limit]:
        pages = int(document["page_count"] or 0)
        height = 150 + round(min(pages, 200) / 200 * 100)
        name = str(document["filename"])
        title = re.sub(r"\.pdf$", "", name, flags=re.IGNORECASE)
        spines.append(
            f'<div class="spine" title="{escape(name)}" style="--h:{height}px;--c:{spine_colour(name)}">'
            f'<div class="spine-title">{escape(title)}</div>'
            f'<div class="spine-pages">{pages}p</div></div>'
        )
    html = f'<div class="shelf">{"".join(spines)}</div>'
    if len(documents) > limit:
        html += f'<div class="shelf-more">and {len(documents) - limit} more in My Documents</div>'
    return html


def page_head(title, subtitle):
    st.markdown(
        f'<div class="page-head"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------
# State and sidebar
# ----------------------------------------------------------------------------
st.session_state.setdefault("page", PAGES[0])
st.session_state.setdefault("upload_nonce", 0)
st.session_state.setdefault("library_id", uuid4().hex)
library_id = st.session_state["library_id"]

documents = list_documents(library_id)
total_pages = sum(int(d["page_count"] or 0) for d in documents)

with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-mark"></div><div class="brand-name">Knowly</div></div>'
        '<div class="brand-tag">Your personal knowledge assistant</div>',
        unsafe_allow_html=True,
    )
    page = st.radio("Navigate", PAGES, key="page", label_visibility="collapsed")

# ----------------------------------------------------------------------------
# Dashboard
# ----------------------------------------------------------------------------
if page == "Dashboard":
    st.markdown(
        '<div class="hero"><h1>Ask your documents. Get the page it came from.</h1>'
        "<p>Add your PDFs and Knowly answers from their text, with the exact pages shown next to every answer.</p></div>",
        unsafe_allow_html=True,
    )
    questions_asked = sum(1 for message in list_messages(library_id) if message["role"] == "user")
    if documents:
        st.markdown(
            f'<p class="tally"><b>{len(documents)}</b> {"document" if len(documents) == 1 else "documents"} on the shelf, '
            f'<b>{total_pages}</b> pages indexed, <b>{questions_asked}</b> '
            f'{"question" if questions_asked == 1 else "questions"} asked.</p>',
            unsafe_allow_html=True,
        )
        st.button("Ask a question", type="primary", on_click=go, args=("Chat with AI",))
        st.markdown('<div class="section-title">On your shelf</div>', unsafe_allow_html=True)
        st.markdown(shelf_html(documents), unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="shelf-empty"><b>Your shelf is empty</b>'
            "<span>Add a PDF and it will appear here as a book you can ask questions about.</span></div>",
            unsafe_allow_html=True,
        )
        st.write("")
        st.button("Add your first PDF", type="primary", on_click=go, args=("My Documents",))
        st.markdown('<div class="section-title">How it works</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="steps">'
            f'<div class="step"><div class="step-n">1</div><div class="step-t">Add a PDF</div>'
            f'<div class="step-d">Upload a text-based PDF up to {LIMIT_MB} MB.</div></div>'
            '<div class="step"><div class="step-n">2</div><div class="step-t">Let Knowly index it</div>'
            '<div class="step-d">It reads every page and splits the text into searchable sections.</div></div>'
            '<div class="step"><div class="step-n">3</div><div class="step-t">Ask in plain language</div>'
            '<div class="step-d">Each answer shows the pages it was drawn from.</div></div>'
            "</div>",
            unsafe_allow_html=True,
        )

# ----------------------------------------------------------------------------
# My Documents
# ----------------------------------------------------------------------------
elif page == "My Documents":
    page_head(
        "My documents",
        f"Add text-based PDFs up to {LIMIT_MB} MB. Scanned PDFs need OCR, which is not supported yet.",
    )
    flash = st.session_state.pop("flash", None)
    if flash:
        st.success(flash)

    uploaded = st.file_uploader(
        "Choose a PDF",
        type=["pdf"],
        label_visibility="collapsed",
        key=f"uploader_{st.session_state['upload_nonce']}",
    )
    process = st.button("Add to library", type="primary", disabled=uploaded is None)
    if uploaded and process:
        if uploaded.size > MAX_UPLOAD_BYTES:
            st.error(f"That file is larger than the {LIMIT_MB} MB limit. Choose a smaller PDF.")
        else:
            result = None
            with st.spinner("Reading pages and building the search index…"):
                try:
                    result = ingest_pdf(uploaded.name, uploaded.getvalue(), library_id)
                except Exception as exc:
                    st.error(str(exc))
            if result:
                st.session_state["flash"] = (
                    f"{result['filename']} is ready: {plural(result['pages'], 'page')} "
                    f"and {plural(result['chunks'], 'searchable section')}."
                )
                st.session_state["upload_nonce"] += 1
                st.rerun()

    st.markdown('<div class="section-title">Library</div>', unsafe_allow_html=True)
    if documents:
        rows = "".join(
            '<div class="lib-row">'
            f'<div class="lib-swatch" style="background:{spine_colour(d["filename"])}"></div>'
            f'<div class="lib-name" title="{escape(str(d["filename"]))}">{escape(str(d["filename"]))}</div>'
            f'<div class="lib-num">{int(d["page_count"] or 0)}</div>'
            f'<div class="lib-num">{int(d["chunk_count"] or 0)}</div>'
            f'<div class="lib-date">{escape(pretty_date(d["created_at"]))}</div>'
            "</div>"
            for d in documents
        )
        st.markdown(
            '<div class="lib-head"><div></div><div>Document</div>'
            '<div style="text-align:right">Pages</div><div style="text-align:right">Sections</div><div>Added</div></div>'
            + rows,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="shelf-empty"><b>Your library is empty</b>'
            "<span>Choose a PDF above and select Add to library.</span></div>",
            unsafe_allow_html=True,
        )

# ----------------------------------------------------------------------------
# Chat
# ----------------------------------------------------------------------------
else:
    page_head("Chat with AI", "Choose one document to focus your answers, or search your complete library.")

    document_ids = [document["id"] for document in documents]
    all_documents_option = "__all_documents__"
    if document_ids and st.session_state.get("selected_document") not in document_ids + [all_documents_option]:
        st.session_state["selected_document"] = document_ids[0]
    selected_document = st.selectbox(
        "Choose a document to chat with",
        options=document_ids + [all_documents_option],
        format_func=lambda value: "All documents" if value == all_documents_option else next(
            document["filename"] for document in documents if document["id"] == value
        ),
        key="selected_document",
        disabled=not documents,
    )
    selected_document_id = None if selected_document == all_documents_option else selected_document

    question = st.chat_input("Ask your documents anything…", disabled=not documents)
    if not question:
        question = st.session_state.pop("pending_question", None)

    history = list_messages(library_id)

    if not documents:
        st.markdown(
            '<div class="empty-chat"><b>Add a PDF to start asking questions</b>'
            "<span>Knowly can only answer from documents in your library.</span></div>",
            unsafe_allow_html=True,
        )
        st.button("Add a PDF", type="primary", on_click=go, args=("My Documents",))
    elif not history and not question:
        st.caption("Try one of these, or type your own question below.")
        for suggestion in SUGGESTIONS:
            st.button(
                suggestion,
                key=f"suggest_{suggestion}",
                on_click=lambda s=suggestion: st.session_state.update(pending_question=s),
            )

    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            saved = json.loads(message["citations_json"] or "[]")
            if saved:
                st.markdown(sources_html(saved), unsafe_allow_html=True)

    if question:
        add_message("user", question, library_id)
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Searching your documents…"):
                try:
                    answer, citations = answer_question(question, library_id, selected_document_id)
                    st.markdown(answer)
                    if citations:
                        st.markdown(sources_html(citations), unsafe_allow_html=True)
                    add_message("assistant", answer, library_id, citations_json(citations))
                except GeminiNotConfiguredError as exc:
                    st.warning(str(exc))
                except Exception as exc:
                    st.error(str(exc))
