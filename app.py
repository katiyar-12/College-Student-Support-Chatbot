"""
Campus Desk — Streamlit front end for the LangGraph student-support pipeline.

Run:   streamlit run app.py
Needs: GROQ_API_KEY in .env, plus academics_handbook.pdf and fee_structure.pdf
       in the same folder as this file.
"""

import os
import re
from pathlib import Path
from typing import Annotated, TypedDict

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Campus Desk", page_icon="🎓", layout="centered")

BASE_DIR = Path(__file__).parent
ACADEMIC_PDF = BASE_DIR / "academics_handbook.pdf"
FEE_PDF = BASE_DIR / "fee_structure.pdf"
NO_RETRIEVAL = "NO RETRIVEL NEEDED"

PROGRAMMES = ["BBA", "BSC", "BCOM (H)"]

ROUTES = {
    "fee": {"label": "Fees", "color": "#B7791F", "bg": "#FDF3DC"},
    "academic": {"label": "Academic rules", "color": "#2B4C9B", "bg": "#E4EBFA"},
    "general": {"label": "General help", "color": "#2F7D5B", "bg": "#E2F4EA"},
}

SUGGESTIONS = [
    ("What is the semester fee for my programme?", "fee"),
    ("When is the last date to pay fees without a late charge?", "fee"),
    ("What is the minimum attendance I need for exams?", "academic"),
    ("What are the rules for taking leave?", "academic"),
    ("Explain what a primary key is in simple words", "general"),
    ("How do I prepare for a campus placement interview?", "general"),
]


# ───────────────────────── Styling ─────────────────────────

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=DM+Sans:wght@400;500;600&display=swap');

:root {
  --ink: #17203D;
  --ink-soft: #55607D;
  --paper: #F4F6FB;
  --card: #FFFFFF;
  --line: #DCE1EE;
  --navy: #1B2A5E;
  --saffron: #F2A93B;
}

html, body, .stApp, [data-testid="stAppViewContainer"] {
  background: var(--paper) !important;
  font-family: 'DM Sans', sans-serif;
  color: var(--ink);
}
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 780px; padding-top: 1.6rem; padding-bottom: 7rem; }

.stApp p, .stApp li, .stApp label, .stApp span, .stApp div[data-testid="stMarkdownContainer"] {
  color: var(--ink);
}

/* Masthead */
.masthead {
  background: var(--navy);
  border-radius: 18px;
  padding: 26px 30px 24px;
  margin-bottom: 22px;
  position: relative;
  overflow: hidden;
}
.masthead::after {
  content: "";
  position: absolute; left: 0; bottom: 0;
  width: 100%; height: 5px;
  background: var(--saffron);
}
.masthead h1 {
  font-family: 'Bricolage Grotesque', sans-serif;
  font-weight: 700;
  font-size: 2.1rem;
  letter-spacing: -0.02em;
  color: #FFFFFF !important;
  margin: 0 0 6px 0;
  padding: 0;
}
.masthead p {
  color: #C9D1EE !important;
  margin: 0;
  font-size: 1rem;
  max-width: 46ch;
  line-height: 1.5;
}
.masthead .who {
  display: inline-block;
  margin-top: 16px;
  background: rgba(255,255,255,0.12);
  color: #FFFFFF !important;
  padding: 5px 13px;
  border-radius: 999px;
  font-size: 0.88rem;
  font-weight: 500;
}
.masthead .who b { color: var(--saffron) !important; font-weight: 600; }

/* Sidebar */
[data-testid="stSidebar"] {
  background: #E9EDF7 !important;
  border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
  font-family: 'Bricolage Grotesque', sans-serif;
  color: var(--ink) !important;
}
.src-row {
  display: flex; align-items: center; gap: 8px;
  font-size: 0.9rem; margin: 6px 0;
}
.dot { width: 9px; height: 9px; border-radius: 50%; flex: none; }
.dot.ok { background: #2F7D5B; }
.dot.missing { background: #C0392B; }

/* Chat */
[data-testid="stChatMessage"] {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 14px 18px;
  margin-bottom: 12px;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  background: #EAF0FF;
  border-color: #CBD8F6;
}
[data-testid="stChatMessage"] p { line-height: 1.6; font-size: 1rem; }

.route-chip {
  display: inline-block;
  font-size: 0.78rem;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 999px;
  margin-bottom: 8px;
}

/* Empty state */
.empty-title {
  font-family: 'Bricolage Grotesque', sans-serif;
  font-size: 1.25rem;
  font-weight: 700;
  margin: 8px 0 2px 0;
}
.empty-sub { color: var(--ink-soft) !important; margin-bottom: 14px; }

/* Buttons (suggestions + clear) */
.stButton > button {
  width: 100%;
  text-align: left;
  justify-content: flex-start;
  background: var(--card);
  color: var(--ink);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 12px 14px;
  font-family: 'DM Sans', sans-serif;
  font-weight: 500;
  line-height: 1.35;
  transition: border-color .15s, background .15s;
}
.stButton > button:hover { border-color: var(--navy); background: #F0F3FC; color: var(--ink); }
.stButton > button:focus-visible { outline: 3px solid var(--saffron); outline-offset: 2px; }

/* Input */
[data-testid="stChatInput"] { border-radius: 14px; }
[data-testid="stChatInput"] textarea { font-family: 'DM Sans', sans-serif; }

/* Expander */
[data-testid="stExpander"] {
  border: 1px solid var(--line) !important;
  border-radius: 10px !important;
  background: #FAFBFE;
}
[data-testid="stExpander"] pre, [data-testid="stExpander"] code { white-space: pre-wrap; }

@media (max-width: 640px) {
  .masthead { padding: 20px 20px 18px; }
  .masthead h1 { font-size: 1.7rem; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ───────────────────────── Pipeline (your LangGraph code) ─────────────────────────

from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class StatePipeline(TypedDict):
    programme: str
    messages: Annotated[list, add_messages]
    query_type: str
    retrieved_text: str


@st.cache_resource(show_spinner="Loading the model and reading the PDFs…")
def load_pipeline():
    """Builds the model, retrievers and graph once, then reuses them on every rerun."""
    from langchain_community.document_loaders import PyPDFLoader
    from langchain_community.vectorstores import FAISS
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    model = init_chat_model(
        "groq:openai/gpt-oss-20b",
        max_retries=10,
        timeout=120,
        temperature=0.1,
    )

    embedding_model = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    def build_retriever(path: Path):
        if not path.exists():
            return None
        docs = PyPDFLoader(str(path)).load()
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = splitter.split_documents(docs)
        store = FAISS.from_documents(chunks, embedding_model)
        return store.as_retriever(search_kwargs={"k": 4})

    academic_retriever = build_retriever(ACADEMIC_PDF)
    fee_retriever = build_retriever(FEE_PDF)

    status = {
        "Academic handbook": academic_retriever is not None,
        "Fee structure": fee_retriever is not None,
    }

    # ---- nodes ----
    def classification_node(state: StatePipeline):
        query = state["messages"][-1].content
        programme = state["programme"]

        prompt = f"""
        You are a query classification assistant for a college student support system.

        Student's programme: {programme}

        Classify the student's query into exactly ONE category:

        1. fee
        - College tuition fees, semester fees, examination fees, and admission fees.
        - Fee payment deadlines, late fees, refunds, and fee-related scholarships.
        - Course-wise or semester-wise fee details.

        2. academic
        - College rules, regulations, and academic policies.
        - Attendance requirements, examination rules, and eligibility criteria.
        - Leave policies, grading, promotion rules, and student discipline.
        - Student conduct and institutional regulations.

        3. general
        - Subject-related doubts and general educational questions.
        - Programming questions, career guidance, and general knowledge.
        - Any query unrelated to college fees or institutional policies.

        CLASSIFICATION RULES:

        - Classify according to the actual intent of the query, not individual keywords.
        - Fee-related queries must be classified as fee.
        - College rules and policy-related queries must be classified as academic.
        - All other queries must be classified as general.
        - The student's programme does not change the classification.
        - Select exactly one category.
        - Do not explain your decision.
        - Do not return JSON, punctuation, or additional text.

        OUTPUT:
        Return exactly one of these words:
        fee
        academic
        general

        Student query: {query}
        """
        raw = model.invoke(prompt).content.strip().lower()
        match = re.search(r"\b(fee|academic|general)\b", raw)
        return {"query_type": match.group(1) if match else "general"}

    def _retrieve(retriever, query: str) -> str:
        if retriever is None:
            return "The required PDF is not loaded, so no document text is available."
        docs = retriever.invoke(query)
        return "\n\n".join(doc.page_content for doc in docs)

    def academic_node(state: StatePipeline):
        return {"retrieved_text": _retrieve(academic_retriever, state["messages"][-1].content)}

    def fee_node(state: StatePipeline):
        return {"retrieved_text": _retrieve(fee_retriever, state["messages"][-1].content)}

    def general_node(state: StatePipeline):
        return {"retrieved_text": NO_RETRIEVAL}

    def final_node(state: StatePipeline):
        programme = state["programme"]
        query = state["messages"][-1].content
        retrieved_text = state["retrieved_text"]

        if retrieved_text == NO_RETRIEVAL:
            prompt = f"""
            You are a helpful AI assistant for {programme} students.
            Answer the student's query clearly, accurately, and in simple language. Explain concepts step by step when needed. Keep the answer relevant to the student's question and avoid unnecessary information.
            If the question is unclear, ask for clarification.

            query is {query}
            """
        else:
            prompt = f"""
            You are a context-based question answering assistant.

            Answer the student's query using ONLY the information provided in the context.

            Instructions:
            - Carefully understand the student's query.
            - Extract the relevant information from the context.
            - Provide a clear, accurate, and concise answer.
            - Do not invent or assume information.
            - If the answer is not available in the context, clearly state that the provided documents do not contain the required information.

            Context:
            {retrieved_text}

            Student Query:
            {query}

            Answer:
            """

        response = model.invoke(prompt)
        return {"messages": [AIMessage(content=response.content.strip())]}

    def router(state: StatePipeline):
        return state["query_type"] if state["query_type"] in ("fee", "academic") else "general"

    # ---- graph ----
    builder = StateGraph(StatePipeline)
    builder.add_node("classify", classification_node)
    builder.add_node("academic", academic_node)
    builder.add_node("fee", fee_node)
    builder.add_node("general", general_node)
    builder.add_node("final", final_node)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", router)
    builder.add_edge("academic", "final")
    builder.add_edge("fee", "final")
    builder.add_edge("general", "final")
    builder.add_edge("final", END)

    return builder.compile(), status


# ───────────────────────── Helpers ─────────────────────────

def route_chip(route: str) -> str:
    r = ROUTES.get(route, ROUTES["general"])
    return (
        f'<span class="route-chip" style="color:{r["color"]};background:{r["bg"]}">'
        f'{r["label"]}</span>'
    )


def render_assistant(msg: dict):
    st.markdown(route_chip(msg["route"]), unsafe_allow_html=True)
    st.markdown(msg["content"])
    if msg.get("context") and msg["context"] != NO_RETRIEVAL:
        with st.expander("Passages from the documents"):
            st.text(msg["context"])


def ask(app, programme: str, query: str) -> dict:
    result = app.invoke(
        {"programme": programme, "messages": [HumanMessage(query)]}
    )
    return {
        "role": "assistant",
        "content": result["messages"][-1].content,
        "route": result.get("query_type", "general"),
        "context": result.get("retrieved_text", ""),
    }


# ───────────────────────── State ─────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []
if "queued" not in st.session_state:
    st.session_state.queued = None

if not os.getenv("GROQ_API_KEY"):
    st.error(
        "GROQ_API_KEY is missing. Add it to a .env file next to app.py "
        "(GROQ_API_KEY=your_key) and restart the app."
    )
    st.stop()

app, pdf_status = load_pipeline()


# ───────────────────────── Sidebar ─────────────────────────

with st.sidebar:
    st.markdown("## Your programme")
    programme = st.selectbox(
        "Programme",
        PROGRAMMES,
        label_visibility="collapsed",
        help="Answers are tailored to the programme you pick.",
    )

    st.markdown("### Documents")
    for name, ok in pdf_status.items():
        st.markdown(
            f'<div class="src-row"><span class="dot {"ok" if ok else "missing"}"></span>'
            f'{name}{"" if ok else " — file not found"}</div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Conversation")
    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.queued = None
        st.rerun()


# ───────────────────────── Main ─────────────────────────

st.markdown(
    f"""
    <div class="masthead">
      <h1>Campus Desk</h1>
      <p>Ask about fees, college rules, or anything you’re studying. Answers about fees and rules come straight from your college documents.</p>
      <span class="who">Answering for <b>{programme}</b></span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Empty state with starter questions
if not st.session_state.messages:
    st.markdown('<div class="empty-title">What would you like to know?</div>', unsafe_allow_html=True)
    st.markdown('<div class="empty-sub">Pick a question to start, or type your own below.</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    for i, (text, _route) in enumerate(SUGGESTIONS):
        if cols[i % 2].button(text, key=f"sugg_{i}"):
            st.session_state.queued = text
            st.rerun()

# History
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user", avatar="🧑‍🎓"):
            st.markdown(msg["content"])
    else:
        with st.chat_message("assistant", avatar="🎓"):
            render_assistant(msg)

# New input
prompt = st.chat_input("Ask a question…")
if st.session_state.queued:
    prompt, st.session_state.queued = st.session_state.queued, None

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🎓"):
        try:
            with st.spinner("Finding the answer…"):
                reply = ask(app, programme, prompt)
            render_assistant(reply)
        except Exception as exc:  # network, rate limit, model errors
            reply = {
                "role": "assistant",
                "content": (
                    "I couldn’t get an answer just now. Check your internet connection "
                    f"and API key, then ask again.\n\n`{type(exc).__name__}: {exc}`"
                ),
                "route": "general",
                "context": "",
            }
            render_assistant(reply)

    st.session_state.messages.append(reply)