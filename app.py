"""The web page. Start it with: streamlit run app.py"""

from pathlib import Path

import streamlit as st

from assistant import ask
from documents import PassageSearch, read_pages, split_into_passages
from language_model import LanguageModel, LanguageModelError

SAMPLE = Path(__file__).with_name("sample_documents") / "college_handbook.md"

st.set_page_config(page_title="Document Question Assistant", page_icon="📄")
st.title("Document Question Assistant")
st.write("Ask a question about a document. The answer shows which part of the document it came from.")

try:
    model = LanguageModel()
except LanguageModelError as problem:
    st.error(str(problem))
    st.stop()

with st.sidebar:
    uploaded = st.file_uploader("Upload a document", type=["pdf", "txt", "md"])
    st.caption(f"Language model: {model.model}")
    if model.provider == "gemini":
        st.warning("Parts of your document are sent to Google. Do not upload private documents.")
    else:
        st.caption("Everything runs on this computer.")

name, data = (uploaded.name, uploaded.getvalue()) if uploaded else (SAMPLE.name, SAMPLE.read_bytes())


@st.cache_resource(show_spinner="Reading the document")
def prepare(file_name, file_data):
    return PassageSearch(split_into_passages(read_pages(file_name, file_data)))


try:
    search = prepare(name, data)
except Exception:
    st.error("This file could not be read. It may be damaged or protected by a password.")
    st.stop()

if not search.passages:
    st.error("No text was found. This may be a scanned document, which contains only pictures of text.")
    st.stop()

st.caption(f"Document: {name} ({len(search.passages)} passages)" + ("" if uploaded else ", the sample document"))

with st.form("question_form"):
    question = st.text_input("Your question", placeholder="How many books can I borrow at a time?")
    pressed = st.form_submit_button("Ask", type="primary")

if pressed and question.strip():
    try:
        with st.spinner("Finding the answer"):
            answer = ask(question.strip(), search, model)
    except LanguageModelError as problem:
        st.error(str(problem))
        st.stop()

    st.subheader("Answer")
    st.markdown(answer.text.replace("$", "\\$"))
    for passage in answer.cited:
        with st.expander(f"Source [{passage.number}] {passage.heading or 'Passage'}, page {passage.page}"):
            st.text(passage.text)
    if answer.steps:
        with st.expander("Tools the model used"):
            for step in answer.steps:
                st.text(step)
