import json
import re
import zlib
from uuid import uuid4
from datetime import datetime
from html import escape

import streamlit as st
from config import MAX_UPLOAD_BYTES
from src.database.db import initialise_database, list_documents, add_message, list_messages
from src.services import ingest_document
from src.rag.pipeline import answer_question, citations_json
from src.llm.gemini_client import GeminiNotConfiguredError

st.set_page_config(page_title="Knowly AI", page_icon="🔖", layout="wide", initial_sidebar_state="collapsed")
initialise_database()

SPINE_COLOURS = ["#1f4f52", "#7b5a2b", "#3c4f73", "#56653a", "#5d3f5e", "#7a3b34"]
SUGGESTIONS = [
    "Summarise the main points",
    "What are the key dates and figures?",
    "List any action items or decisions",
]
LIMIT_MB = max(1, round(MAX_UPLOAD_BYTES / (1024 * 1024)))

# ----------------------------------------------------------------------------
# Styling
# Palette: ink #060a11, panel #0d1420, rule #1f2e45, text #e6edf7,
#          muted #7f93ad, cyan #38e1ff, mint #4dffb0
# Type:    Chakra Petch (display), IBM Plex Sans (reading), JetBrains Mono (console UI)
# ----------------------------------------------------------------------------
STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --bg: #060a11;
    --panel: #0d1420;
    --panel-2: #121c2c;
    --line: #1f2e45;
    --text: #e6edf7;
    --muted: #7f93ad;
    --cyan: #38e1ff;
    --cyan-ink: #031318;
    --mint: #4dffb0;
    --display: 'Chakra Petch', 'Segoe UI', system-ui, sans-serif;
    --ui: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
    --mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
}

html, body { background: var(--bg); }
.stApp {
    color: var(--text); font-family: var(--ui); background-color: var(--bg);
    background-image:
        radial-gradient(900px 420px at 15% -8%, rgba(56, 225, 255, .12), transparent 70%),
        linear-gradient(rgba(130, 170, 220, .05) 1px, transparent 1px),
        linear-gradient(90deg, rgba(130, 170, 220, .05) 1px, transparent 1px);
    background-size: auto, 44px 44px, 44px 44px;
    background-attachment: fixed;
}
::selection { background: var(--cyan); color: var(--cyan-ink); }
#MainMenu, footer, .stDeployButton, [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { visibility: hidden; display: none; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 940px; padding: 1.8rem 2rem 7rem; }
[data-testid="stMarkdownContainer"] p { color: var(--text); }
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted); font-family: var(--mono); font-size: .8rem; }
a { color: var(--cyan); }
button:focus-visible, textarea:focus-visible, input:focus-visible, a:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-thumb { background: #22344f; border-radius: 6px; }
::-webkit-scrollbar-track { background: transparent; }

/* ---------- Top bar ---------- */
.topbar { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap;
    padding: .3rem 0 1rem; border-bottom: 1px solid var(--line); }
.logo { display: flex; align-items: center; gap: .65rem; font-family: var(--mono); font-weight: 600; font-size: 1rem; letter-spacing: -.01em; }
.logo-mark { position: relative; width: 22px; height: 22px; border: 2px solid var(--cyan); border-radius: 6px;
    box-shadow: 0 0 14px rgba(56, 225, 255, .45); }
.logo-mark::after { content: ""; position: absolute; inset: 4px; background: var(--cyan); border-radius: 2px; }
.chips { display: flex; gap: .5rem; flex-wrap: wrap; }
.chip { display: inline-flex; align-items: center; gap: .4rem; font-family: var(--mono); font-size: .76rem; color: var(--muted);
    border: 1px solid var(--line); border-radius: 6px; padding: .28rem .6rem; background: rgba(13, 20, 32, .75); }
.chip b { color: var(--text); font-weight: 500; }
.chip .dot { width: 7px; height: 7px; border-radius: 50%; background: #4a5b75; }
.chip.live .dot { background: var(--mint); box-shadow: 0 0 8px var(--mint); }
.chip.live b { color: var(--mint); }

/* ---------- Hero ---------- */
.hero { padding: 2.8rem 0 1.4rem; }
.hero h1 { font-family: var(--display); font-weight: 600; color: var(--text); font-size: clamp(2.3rem, 5.6vw, 3.9rem);
    line-height: 1.05; letter-spacing: -.02em; margin: 0 0 1rem; padding: 0; }
.hero h1::after { content: ""; display: inline-block; width: .5em; height: .09em; margin-left: .14em;
    background: var(--cyan); box-shadow: 0 0 14px rgba(56, 225, 255, .7); animation: blink 1.1s steps(1) infinite; }
.hero p { color: var(--muted); font-size: 1.08rem; line-height: 1.55; max-width: 36em; margin: 0; }
@keyframes blink { 50% { opacity: 0; } }

/* ---------- Controls ---------- */
[data-testid="stWidgetLabel"] p { font-family: var(--mono); font-size: .78rem; color: var(--muted); }
[data-testid="stFileUploaderDropzone"] { position: relative; background: rgba(13, 20, 32, .8); border: 1px dashed #2b4263; border-radius: 10px; }
[data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
[data-testid="stFileUploaderDropzone"]::before, [data-testid="stFileUploaderDropzone"]::after {
    content: ""; position: absolute; width: 14px; height: 14px; border: 0 solid var(--cyan); pointer-events: none; }
[data-testid="stFileUploaderDropzone"]::before { top: -1px; left: -1px; border-top-width: 2px; border-left-width: 2px; border-top-left-radius: 10px; }
[data-testid="stFileUploaderDropzone"]::after { bottom: -1px; right: -1px; border-bottom-width: 2px; border-right-width: 2px; border-bottom-right-radius: 10px; }
[data-baseweb="select"] > div { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; color: var(--text);
    font-family: var(--mono); font-size: .9rem; }
[data-baseweb="select"] > div:focus-within { border-color: var(--cyan); box-shadow: 0 0 0 3px rgba(56, 225, 255, .15); }
[data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] { background: var(--panel-2); }
[role="option"] { font-family: var(--mono); font-size: .88rem; }
[role="option"]:hover, [role="option"][aria-selected="true"] { background: rgba(56, 225, 255, .1); }
[data-testid="stAlert"] { border-radius: 8px; }
[data-testid="stSpinner"] { font-family: var(--mono); color: var(--muted); }

button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: var(--cyan); border: 1px solid var(--cyan); color: var(--cyan-ink); border-radius: 8px; padding: .55rem 1rem;
    font-family: var(--mono); font-size: .88rem; transition: box-shadow .15s ease, background .15s ease; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color: var(--cyan-ink); font-family: var(--mono); font-weight: 600; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
    background: #6aeaff; border-color: #6aeaff; color: var(--cyan-ink); box-shadow: 0 0 22px rgba(56, 225, 255, .4); }
button[kind="primary"]:disabled, button[data-testid="stBaseButton-primary"]:disabled {
    background: var(--panel-2); border-color: var(--line); box-shadow: none; opacity: 1; }
button[kind="primary"]:disabled p, button[data-testid="stBaseButton-primary"]:disabled p { color: var(--muted); }
button[kind="secondary"], button[data-testid="stBaseButton-secondary"] {
    background: var(--panel); border: 1px solid var(--line); border-radius: 8px; color: var(--text);
    font-family: var(--mono); font-size: .85rem; }
button[kind="secondary"] p, button[data-testid="stBaseButton-secondary"] p { font-family: var(--mono); font-size: .85rem; }
button[kind="secondary"] p::before, button[data-testid="stBaseButton-secondary"] p::before { content: "› "; color: var(--cyan); }
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover {
    background: var(--panel-2); border-color: var(--cyan); color: var(--text); }

/* ---------- Chat ---------- */
[data-testid="stChatMessage"] { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 1rem 1.15rem; margin: .65rem 0; }
[data-testid="stChatMessage"]:has([data-testid*="assistant" i]) { border-left: 3px solid var(--mint); }
[data-testid="stChatMessage"]:has([data-testid*="user" i]) { background: var(--panel-2); border-left: 3px solid var(--cyan); }
[data-testid*="Avatar" i] { border-radius: 6px; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p,
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li { font-family: var(--ui); font-size: 1rem; line-height: 1.65; }
[data-testid="stChatMessage"] h1, [data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 { font-family: var(--display); letter-spacing: -.01em; }
[data-testid="stMarkdownContainer"] code { font-family: var(--mono); background: var(--panel-2); color: var(--cyan);
    border: 1px solid var(--line); border-radius: 4px; padding: .05em .35em; font-size: .88em; }
[data-testid="stMarkdownContainer"] pre code { border: 0; color: var(--text); }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: var(--bg); }
[data-testid="stChatInput"] { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; }
[data-testid="stChatInput"] > div { background: transparent; }
[data-testid="stChatInput"] textarea { color: var(--text); font-family: var(--ui); }
[data-testid="stChatInput"]:focus-within { border-color: var(--cyan); box-shadow: 0 0 0 3px rgba(56, 225, 255, .15), 0 0 26px rgba(56, 225, 255, .12); }

.sources-label { color: var(--muted); font-family: var(--mono); font-size: .78rem; margin: 1rem 0 .2rem; }
.sources-label::before { content: "// "; color: var(--cyan); }
.source-name { display: inline-flex; align-items: center; margin: .4rem .45rem .1rem 0; padding: .4rem .7rem;
    background: var(--bg); border: 1px solid var(--line); border-radius: 6px; color: var(--text);
    font-family: var(--mono); font-size: .8rem; }
.empty-chat, .shelf-empty { border: 1px dashed #2b4263; border-radius: 10px; padding: 2rem 1.6rem; margin-bottom: 1rem; background: rgba(13, 20, 32, .6); }
.empty-chat b, .shelf-empty b { font-family: var(--display); font-size: 1.25rem; font-weight: 600; display: block; margin-bottom: .3rem; }
.empty-chat span, .shelf-empty span { color: var(--muted); }

/* ---------- Document spines (used by shelf_html) ---------- */
.shelf { display: flex; align-items: flex-end; gap: 6px; padding: 14px 18px 0; overflow-x: auto; border-bottom: 3px solid var(--cyan);
    box-shadow: 0 10px 24px -14px rgba(56, 225, 255, .5); }
.spine { flex: 0 0 auto; width: 46px; height: var(--h); background: var(--c); border-top: 3px solid var(--cyan);
    border-radius: 4px 4px 0 0; display: flex; flex-direction: column; align-items: center; justify-content: space-between;
    padding: .75rem 0 .65rem; color: #eaf6fb; transition: transform .15s ease; }
.spine:hover { transform: translateY(-8px); }
.spine-title { writing-mode: vertical-rl; font-family: var(--mono); font-size: .8rem; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; max-height: calc(var(--h) - 62px); }
.spine-pages { font-family: var(--mono); font-size: .7rem; opacity: .8; }
.shelf-more { color: var(--muted); font-family: var(--mono); font-size: .8rem; margin-top: .8rem; }

@media (max-width: 720px) {
    .block-container { padding: 1.2rem 1rem 7rem; }
    .hero { padding-top: 2rem; }
}
@media (prefers-reduced-motion: reduce) {
    .hero h1::after { animation: none; }
    .spine { transition: none; }
    .spine:hover { transform: none; }
}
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
# One-page workspace
# ----------------------------------------------------------------------------
st.session_state.setdefault("upload_nonce", 0)
st.session_state.setdefault("library_id", uuid4().hex)
library_id = st.session_state["library_id"]
documents = list_documents(library_id)

status_chip = (
    '<span class="chip live"><span class="dot"></span><b>ready</b></span>'
    if documents
    else '<span class="chip"><span class="dot"></span><b>waiting for a file</b></span>'
)

st.markdown(
    '<div class="topbar">'
    '<div class="logo"><span class="logo-mark"></span>knowly.ai</div>'
    '<div class="chips">'
    f'{status_chip}'
    f'<span class="chip">documents <b>{len(documents)}</b></span>'
    '</div></div>'
    '<div class="hero"><h1>Chat with your documents.</h1>'
    f'<p>Upload a file up to {LIMIT_MB} MB, then ask anything.</p></div>',
    unsafe_allow_html=True,
)

flash = st.session_state.pop("flash", None)
if flash:
    st.success(flash)

upload_column, action_column = st.columns([4, 1], vertical_alignment="bottom")
with upload_column:
    uploaded = st.file_uploader(
        "Upload a file", type=["pdf", "docx", "txt", "md"],
        key=f"uploader_{st.session_state['upload_nonce']}"
    )
with action_column:
    process = st.button("Upload file", type="primary", disabled=uploaded is None, use_container_width=True)

if uploaded and process:
    if uploaded.size > MAX_UPLOAD_BYTES:
        st.error(f"That file is larger than the {LIMIT_MB} MB limit. Choose a smaller file.")
    else:
        result = None
        with st.spinner("Reading pages and building the search index…"):
            try:
                result = ingest_document(uploaded.name, uploaded.getvalue(), library_id)
            except Exception as exc:
                st.error(str(exc))
        if result:
            st.session_state["flash"] = f"{result['filename']} is ready to chat with."
            st.session_state["upload_nonce"] += 1
            st.rerun()

document_ids = [document["id"] for document in documents]
all_documents_option = "__all_documents__"
if document_ids and st.session_state.get("selected_document") not in document_ids + [all_documents_option]:
    st.session_state["selected_document"] = document_ids[0]

if documents:
    selected_document = st.selectbox(
        "Chat with", options=document_ids + [all_documents_option],
        format_func=lambda value: "All documents" if value == all_documents_option else next(
            document["filename"] for document in documents if document["id"] == value
        ), key="selected_document",
    )
    selected_document_id = None if selected_document == all_documents_option else selected_document
    if selected_document_id:
        st.caption("Gemini receives the full selected document for each answer.")
    else:
        st.caption("All-documents mode finds the most relevant passages across your library.")
else:
    selected_document_id = None
    st.markdown(
        '<div class="empty-chat"><b>Upload a file to begin</b>'
        '<span>Select a file above, then start asking questions.</span></div>',
        unsafe_allow_html=True,
    )

history = list_messages(library_id)
if documents and not history:
    st.caption("Try one of these, or type your own question below.")
    for suggestion in SUGGESTIONS:
        st.button(
            suggestion, key=f"suggest_{suggestion}",
            on_click=lambda s=suggestion: st.session_state.update(pending_question=s),
        )

for message in history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        saved = json.loads(message["citations_json"] or "[]")
        if saved:
            st.markdown(sources_html(saved), unsafe_allow_html=True)

question = st.chat_input("Ask your documents anything…", disabled=not documents)
if not question:
    question = st.session_state.pop("pending_question", None)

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
