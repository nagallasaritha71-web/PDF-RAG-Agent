import streamlit as st
import requests
import time

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PDF RAG Agent",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global styles ──────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Dark gradient background */
    .stApp {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
        min-height: 100vh;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.04);
        border-right: 1px solid rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(12px);
    }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }

    /* Hero banner */
    .hero {
        background: linear-gradient(120deg, rgba(99,102,241,0.25), rgba(168,85,247,0.25));
        border: 1px solid rgba(168,85,247,0.3);
        border-radius: 20px;
        padding: 2rem 2.5rem;
        margin-bottom: 2rem;
        backdrop-filter: blur(10px);
    }
    .hero h1 {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #a78bfa, #60a5fa, #f472b6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 0.4rem 0;
    }
    .hero p { color: #94a3b8; font-size: 1rem; margin: 0; }

    /* Chat bubbles */
    .bubble-user {
        display: flex;
        justify-content: flex-end;
        margin: 1rem 0;
    }
    .bubble-user .inner {
        background: linear-gradient(135deg, #6366f1, #8b5cf6);
        color: #fff;
        padding: 0.85rem 1.2rem;
        border-radius: 18px 18px 4px 18px;
        max-width: 70%;
        font-size: 0.95rem;
        box-shadow: 0 4px 20px rgba(99,102,241,0.3);
        line-height: 1.6;
    }
    .bubble-bot {
        display: flex;
        justify-content: flex-start;
        margin: 1rem 0;
    }
    .bubble-bot .inner {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.1);
        color: #e2e8f0;
        padding: 0.85rem 1.2rem;
        border-radius: 18px 18px 18px 4px;
        max-width: 75%;
        font-size: 0.95rem;
        backdrop-filter: blur(8px);
        line-height: 1.7;
    }

    /* Source card */
    .source-card {
        background: rgba(99,102,241,0.08);
        border: 1px solid rgba(99,102,241,0.25);
        border-radius: 12px;
        padding: 0.75rem 1rem;
        margin: 0.4rem 0;
        font-size: 0.82rem;
        color: #cbd5e1;
    }
    .source-card strong { color: #a78bfa; }

    /* Status pill */
    .pill-ok  { background:#052e16; color:#4ade80; border:1px solid #16a34a;
                padding:3px 12px; border-radius:999px; font-size:0.78rem; font-weight:600; }
    .pill-err { background:#3f0e0e; color:#f87171; border:1px solid #b91c1c;
                padding:3px 12px; border-radius:999px; font-size:0.78rem; font-weight:600; }

    /* Upload box */
    [data-testid="stFileUploader"] {
        background: rgba(255,255,255,0.03);
        border: 2px dashed rgba(168,85,247,0.4) !important;
        border-radius: 14px;
        padding: 0.5rem;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.5rem 1.5rem !important;
        transition: opacity 0.2s, transform 0.1s !important;
    }
    .stButton > button:hover { opacity: 0.9 !important; transform: translateY(-1px) !important; }

    /* Text input */
    .stTextInput input {
        background: rgba(255,255,255,0.06) !important;
        border: 1px solid rgba(255,255,255,0.12) !important;
        border-radius: 12px !important;
        color: #e2e8f0 !important;
        padding: 0.6rem 1rem !important;
    }
    .stTextInput input:focus {
        border-color: #8b5cf6 !important;
        box-shadow: 0 0 0 3px rgba(139,92,246,0.2) !important;
    }

    /* Divider */
    hr { border-color: rgba(255,255,255,0.08) !important; }

    /* Scrollable chat area */
    .chat-container {
        max-height: 52vh;
        overflow-y: auto;
        padding-right: 0.5rem;
    }
    .chat-container::-webkit-scrollbar { width: 4px; }
    .chat-container::-webkit-scrollbar-track { background: transparent; }
    .chat-container::-webkit-scrollbar-thumb { background: rgba(139,92,246,0.4); border-radius: 4px; }

    /* Metric label colours */
    [data-testid="stMetricLabel"] p { color: #94a3b8 !important; font-size:0.8rem !important; }
    [data-testid="stMetricValue"]   { color: #a78bfa !important; font-size:1.5rem !important; }

    /* Hide default streamlit header chrome */
    #MainMenu, footer, header { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Constants ──────────────────────────────────────────────────────────────────
API_BASE = "http://127.0.0.1:8000/api"

# ── Session state ──────────────────────────────────────────────────────────────
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []          # list of {"role","content","sources"}
if "uploaded_pdfs" not in st.session_state:
    st.session_state.uploaded_pdfs = []         # list of filenames successfully indexed
if "backend_ok" not in st.session_state:
    st.session_state.backend_ok = None

# ── Helpers ────────────────────────────────────────────────────────────────────
def check_health() -> bool:
    try:
        r = requests.get(f"{API_BASE}/health", timeout=4)
        return r.status_code == 200
    except Exception:
        return False

def _handle_response(r: requests.Response):
    try:
        data = r.json()
    except Exception:
        data = None

    if not r.ok:
        if isinstance(data, dict) and "detail" in data:
            raise RuntimeError(str(data["detail"]))
        r.raise_for_status()
    return data


def upload_pdf(file_bytes: bytes, filename: str):
    r = requests.post(
        f"{API_BASE}/upload",
        files={"file": (filename, file_bytes, "application/pdf")},
        timeout=180,
    )
    return _handle_response(r)


def ask_question(question: str):
    r = requests.post(
        f"{API_BASE}/ask",
        json={"question": question},
        timeout=120,
    )
    return _handle_response(r)

def render_sources(sources: list):
    if not sources:
        return
    with st.expander(f"📎 {len(sources)} source(s) used", expanded=False):
        for s in sources:
            st.markdown(
                f"""<div class="source-card">
                    <strong>📄 {s['document']}</strong> &nbsp;·&nbsp; Page {s['page']}<br/>
                    <span style="opacity:0.75">{s['content'][:280].strip()}{'…' if len(s['content']) > 280 else ''}</span>
                </div>""",
                unsafe_allow_html=True,
            )

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔮 PDF RAG Agent")
    st.markdown("---")

    # Backend status
    if st.button("🔄 Check Backend", use_container_width=True):
        st.session_state.backend_ok = check_health()

    if st.session_state.backend_ok is None:
        st.session_state.backend_ok = check_health()

    if st.session_state.backend_ok:
        st.markdown('<span class="pill-ok">● API Online</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="pill-err">● API Offline</span>', unsafe_allow_html=True)
        st.warning("Start the backend:\n```\npython run.py\n```")

    st.markdown("---")

    # ── PDF Upload ─────────────────────────────────────────────────────────────
    st.markdown("### 📤 Upload PDF")
    uploaded_file = st.file_uploader(
        "Drop a PDF here",
        type=["pdf"],
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        if st.button("⚡ Index PDF", use_container_width=True):
            if not st.session_state.backend_ok:
                st.error("Backend is offline.")
            else:
                with st.spinner(f"Indexing {uploaded_file.name} ..."):
                    try:
                        result = upload_pdf(
                            file_bytes=uploaded_file.getvalue(),
                            filename=uploaded_file.name,
                        )
                        if uploaded_file.name not in st.session_state.uploaded_pdfs:
                            st.session_state.uploaded_pdfs.append(uploaded_file.name)
                        st.success(
                            f"Indexed: {result['filename']}\n\n"
                            f"Chunks: {result['chunks_created']}"
                        )
                    except Exception as e:
                        st.error(f"Upload failed: {e}")

    st.markdown("---")

    # ── Indexed PDFs list ──────────────────────────────────────────────────────
    st.markdown("### 📚 Indexed PDFs")
    if st.session_state.uploaded_pdfs:
        for pdf in st.session_state.uploaded_pdfs:
            st.markdown(f"- 📄 `{pdf}`")
    else:
        st.caption("No PDFs indexed yet.")

    st.markdown("---")

    # ── Stats ──────────────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    col1.metric("PDFs", len(st.session_state.uploaded_pdfs))
    col2.metric("Chats", len(st.session_state.chat_history) // 2)

    # ── Clear chat ─────────────────────────────────────────────────────────────
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

# ── Main content ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="hero">
        <h1>📄 PDF RAG Agent</h1>
        <p>Upload your PDF documents and ask anything — powered by Gemini + ChromaDB</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Chat history ───────────────────────────────────────────────────────────────
chat_placeholder = st.container()

with chat_placeholder:
    if not st.session_state.chat_history:
        st.markdown(
            """
            <div style="text-align:center;padding:3rem 0;color:#475569;">
                <div style="font-size:3.5rem;margin-bottom:1rem;">💬</div>
                <div style="font-size:1.1rem;font-weight:500;color:#64748b;">
                    Upload a PDF on the left, then ask your first question below.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="chat-container">', unsafe_allow_html=True)
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(
                    f'<div class="bubble-user"><div class="inner">🧑 {msg["content"]}</div></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="bubble-bot"><div class="inner">🤖 {msg["content"]}</div></div>',
                    unsafe_allow_html=True,
                )
                render_sources(msg.get("sources", []))
        st.markdown("</div>", unsafe_allow_html=True)

st.markdown("---")

# ── Input row ──────────────────────────────────────────────────────────────────
col_input, col_send = st.columns([8, 1])

with col_input:
    question = st.text_input(
        "Ask a question",
        placeholder="e.g. What are the main conclusions of this document?",
        label_visibility="collapsed",
        key="question_input",
    )

with col_send:
    send = st.button("Send", use_container_width=True)

# ── Handle send ────────────────────────────────────────────────────────────────
if send and question.strip():
    if not st.session_state.backend_ok:
        st.error("Backend is offline. Start it with: python run.py")
    elif not st.session_state.uploaded_pdfs:
        st.warning("Please upload and index at least one PDF first.")
    else:
        st.session_state.chat_history.append(
            {"role": "user", "content": question.strip(), "sources": []}
        )

        with st.spinner("Thinking ..."):
            try:
                result = ask_question(question.strip())
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": result["answer"],
                        "sources": result.get("sources", []),
                    }
                )
            except Exception as e:
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": f"Error: {e}",
                        "sources": [],
                    }
                )

        st.rerun()
