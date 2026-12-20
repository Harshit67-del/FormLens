import os

import streamlit as st
from google import genai
from google.genai import types

# If this model name stops working, open https://aistudio.google.com
# and copy a current free model name (e.g. a "flash" model).
MODEL = "gemini-3.5-flash-lite"

LANGUAGES = ["English", "Hindi", "Marathi", "Gujarati", "Tamil", "Telugu", "Bengali"]

st.set_page_config(page_title="FormLens", page_icon="🔍", layout="centered")


def get_api_key():
    """Read the key from an environment variable or Streamlit secrets."""
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None


def build_prompt(language, level):
    return f"""You are FormLens, a friendly assistant that helps ordinary people
understand confusing forms and documents (bank forms, government forms, rental
agreements, insurance papers, bills, legal notices, etc.).

Read the attached document carefully and explain it in {language}.
Use very simple words, short sentences, and a {level} level of detail.
Assume the reader has no legal, financial or technical background.

Structure your answer with exactly these headings:

## 📄 What is this document?
One or two sentences.

## 🔑 Key points
Short bullet points of the most important information.

## ✅ What you need to do
Step-by-step list of actions, fields to fill, documents to attach, and deadlines.

## ⚠️ Watch out for
Fees, hidden charges, penalties, deadlines, auto-renewals, risky clauses or
anything the reader could easily miss. If there is nothing risky, say so.

## 📖 Difficult words explained
A short list of hard terms from the document with a one-line simple meaning.

Rules:
- Only use information that is actually in the document. Do not invent details.
- If part of the document is unreadable, say which part.
- Keep numbers, dates and names exactly as written.
- End with one line reminding the reader to check with an expert for
  important legal or financial decisions."""


def ask_gemini(client, file_bytes, mime_type, prompt):
    response = client.models.generate_content(
        model=MODEL,
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
    )
    return response.text


st.title("🔍 FormLens")
st.caption("Scan any form or document and understand it in simple words.")

api_key = get_api_key()
if not api_key:
    st.error(
        "Gemini API key not found. Set it as an environment variable "
        "`GEMINI_API_KEY` (or in Streamlit secrets) and restart the app."
    )
    st.stop()

client = genai.Client(api_key=api_key)

with st.sidebar:
    st.header("Settings")
    language = st.selectbox("Explain in", LANGUAGES)
    level = st.select_slider(
        "Detail level", options=["very short", "normal", "detailed"], value="normal"
    )
    st.markdown("---")
    st.caption(
        "FormLens gives a simple explanation only. It is not legal or "
        "financial advice."
    )

tab_upload, tab_camera = st.tabs(["📁 Upload file", "📷 Use camera"])

with tab_upload:
    uploaded = st.file_uploader(
        "Upload an image or PDF", type=["png", "jpg", "jpeg", "pdf"]
    )

with tab_camera:
    photo = st.camera_input("Take a photo of your document")

source = uploaded or photo

if source is not None:
    file_bytes = source.getvalue()
    mime_type = source.type or "image/jpeg"

    if mime_type.startswith("image/"):
        st.image(file_bytes, caption="Your document", use_container_width=True)
    else:
        st.info(f"📄 PDF uploaded: {source.name}")

    if st.button("✨ Explain this document", type="primary"):
        with st.spinner("Reading your document..."):
            try:
                result = ask_gemini(
                    client, file_bytes, mime_type, build_prompt(language, level)
                )
                st.session_state["result"] = result
                st.session_state["file_bytes"] = file_bytes
                st.session_state["mime_type"] = mime_type
            except Exception as e:
                st.error(f"Something went wrong: {e}")

if "result" in st.session_state:
    st.markdown("---")
    st.markdown(st.session_state["result"])

    st.download_button(
        "⬇️ Download explanation",
        data=st.session_state["result"],
        file_name="formlens_explanation.txt",
    )

    st.markdown("---")
    st.subheader("💬 Ask a question about this document")
    question = st.text_input("For example: What is the last date to submit this?")
    if question:
        with st.spinner("Thinking..."):
            try:
                follow_prompt = (
                    f"Answer the question below about the attached document in "
                    f"{language}, using very simple words. Only use information "
                    f"from the document. If the answer is not in the document, "
                    f"say so.\n\nQuestion: {question}"
                )
                answer = ask_gemini(
                    client,
                    st.session_state["file_bytes"],
                    st.session_state["mime_type"],
                    follow_prompt,
                )
                st.markdown(answer)
            except Exception as e:
                st.error(f"Something went wrong: {e}")