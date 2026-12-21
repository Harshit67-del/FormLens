import json
import os

import streamlit as st
from google import genai
from google.genai import types

# If this model name stops working, open https://aistudio.google.com
# and copy a current free model name (e.g. a "flash" model).
MODEL = "gemini-3.5-flash-lite"

LANGUAGES = ["English", "Hindi", "Marathi", "Gujarati", "Tamil", "Telugu", "Bengali"]

# Gemini replies with this exact word when the file is not a document or form.
NOT_DOC_MARKER = "NOT_A_DOCUMENT"
NOT_DOC_MESSAGE = "Please send an image of a valid form or document."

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

STEP 1 - CHECK THE FILE FIRST
Decide whether the attached file shows a document or form.

Treat it as a VALID document if it shows paper or digital text content such as:
a form, letter, notice, bill, receipt, certificate, contract, agreement,
application, statement, table of information, or a page from any of these.
Be generous about image quality. It is still VALID if the photo is taken at an
angle, from above, on a floor or table, is crumpled or folded, has shadows or
glare, has fingers or the background visible, is slightly blurry, is a
screenshot or a scan, was downloaded from a website, is a PDF page, or is
handwritten.

It is NOT valid if it mainly shows something else: a person or selfie, an
animal, a place, a landscape, food, an object, a meme, artwork, a chat
conversation, an app screen with no document or form in it, or a blank or
unrecognisable image.

If it is NOT a valid document or form, reply with exactly this single word and
absolutely nothing else:
{NOT_DOC_MARKER}
Do not describe the image. Do not explain. Do not apologise.

STEP 2 - EXPLAIN THE DOCUMENT (only if it is valid)
Explain it in {language}.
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


def build_fields_prompt(language):
    return f"""You are FormLens. Look at the attached form or document and list
the pieces of information that the person must fill in or provide, in the order
they appear.

Return ONLY a JSON array. No extra words, no code fences.
Each item in the array must be an object with these keys:
- "label": the field name as written on the form (short)
- "question": a friendly question asking the person for this information, in
  {language}, using very simple words
- "hint": one short sentence in {language} saying what to write and where to
  find it
- "example": a short made-up example answer (never real personal data)
- "sensitive": true if it is an ID number, bank account number, password, PIN
  or OTP, otherwise false

Rules:
- Include only things the person fills in. Skip instructions and boxes marked
  "for office use only".
- Merge tiny related boxes into one field (for example house number, street
  and city become one "Address" field).
- At most 25 items.
- If there is nothing for the person to fill in (for example a bill or a
  notice), return an empty array: []"""


def ask_gemini(client, file_bytes, mime_type, prompt):
    response = client.models.generate_content(
        model=MODEL,
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
    )
    return response.text or ""


def is_not_document(text):
    """True if Gemini said the file is not a document or form."""
    return NOT_DOC_MARKER in text.strip()[:60].upper()


def parse_fields(text):
    """Turn Gemini's JSON reply into a clean list of fields."""
    text = (text or "").strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1 or end < start:
        return []
    try:
        data = json.loads(text[start : end + 1])
    except Exception:
        return []
    if not isinstance(data, list):
        return []

    fields = []
    for item in data:
        if not isinstance(item, dict):
            continue
        question = str(item.get("question", "")).strip()
        if not question:
            continue
        fields.append(
            {
                "label": str(item.get("label", "")).strip() or question,
                "question": question,
                "hint": str(item.get("hint", "")).strip(),
                "example": str(item.get("example", "")).strip(),
                "sensitive": str(item.get("sensitive", "")).lower() == "true",
            }
        )
    return fields[:30]


def reset_guide():
    """Forget the step-by-step form helper (used for a new document)."""
    for key in ("guide_fields", "guide_answers", "guide_step"):
        st.session_state.pop(key, None)
    for key in [k for k in st.session_state.keys() if k.startswith("ans_")]:
        st.session_state.pop(key, None)


def render_guide(client, language):
    """Step-by-step helper that asks one question at a time."""
    st.markdown("---")
    st.subheader("🧭 Help me fill this form")

    fields = st.session_state.get("guide_fields")

    # --- Not started yet ---
    if fields is None:
        st.write(
            "Answer a few simple questions, one at a time, and FormLens will "
            "get your answers ready to copy onto the form."
        )
        if st.button("▶️ Start step-by-step help"):
            ok = False
            with st.spinner("Finding the parts you need to fill in..."):
                try:
                    raw = ask_gemini(
                        client,
                        st.session_state["file_bytes"],
                        st.session_state["mime_type"],
                        build_fields_prompt(language),
                    )
                    st.session_state["guide_fields"] = parse_fields(raw)
                    st.session_state["guide_answers"] = {}
                    st.session_state["guide_step"] = 0
                    ok = True
                except Exception as e:
                    st.error(f"Something went wrong: {e}")
            if ok:
                st.rerun()
        return

    # --- Nothing to fill in ---
    if not fields:
        st.info(
            "I couldn't find anything for you to fill in on this document. "
            "It may be a notice or a bill."
        )
        if st.button("🔄 Try again"):
            reset_guide()
            st.rerun()
        return

    total = len(fields)
    step = st.session_state.get("guide_step", 0)
    answers = st.session_state["guide_answers"]

    # --- Asking the questions ---
    if step < total:
        f = fields[step]
        st.progress(step / total, text=f"Question {step + 1} of {total}")
        st.markdown(f"**{f['question']}**")
        if f["hint"]:
            st.caption("💡 " + f["hint"])
        if f["example"]:
            st.caption("Example: " + f["example"])
        if f["sensitive"]:
            st.warning(
                "🔒 This is private information. Never share OTPs, PINs or "
                "passwords. If you prefer, skip this and write it directly on "
                "the form."
            )

        key = f"ans_{step}"
        if key not in st.session_state:
            st.session_state[key] = answers.get(step, "")
        value = st.text_input("Your answer", key=key)

        col_back, col_skip, col_next = st.columns(3)
        with col_back:
            go_back = st.button("⬅️ Back", disabled=(step == 0))
        with col_skip:
            skip = st.button("⏭️ Skip")
        with col_next:
            go_next = st.button("Next ➡️", type="primary")

        if go_back:
            st.session_state["guide_step"] = step - 1
            st.rerun()
        if skip:
            answers[step] = ""
            st.session_state["guide_step"] = step + 1
            st.rerun()
        if go_next:
            answers[step] = value.strip()
            st.session_state["guide_step"] = step + 1
            st.rerun()
        return

    # --- All questions answered: show the summary ---
    st.progress(1.0, text="All done!")
    st.success("🎉 Your answers are ready. Copy them onto your form.")

    lines = []
    for i, f in enumerate(fields):
        ans = answers.get(i, "") or "(left blank)"
        st.markdown(f"**{f['label']}:** {ans}")
        lines.append(f"{f['label']}: {ans}")

    st.caption("🔒 Your answers stay in this session. FormLens does not save them.")

    st.download_button(
        "⬇️ Download my answers",
        data="\n".join(lines),
        file_name="formlens_my_answers.txt",
    )

    col_edit, col_restart = st.columns(2)
    with col_edit:
        if st.button("✏️ Edit my answers"):
            st.session_state["guide_step"] = 0
            st.rerun()
    with col_restart:
        if st.button("🔄 Start over"):
            reset_guide()
            st.rerun()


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

mode = st.radio(
    "How do you want to add your document?",
    ["📁 Upload file", "📷 Use camera"],
    horizontal=True,
)

# Only the chosen widget is created, so the camera starts only when the user
# picks "Use camera" (a camera hidden inside an inactive tab misbehaves on phones).
if mode == "📁 Upload file":
    source = st.file_uploader(
        "Upload an image or PDF", type=["png", "jpg", "jpeg", "pdf"]
    )
else:
    st.caption("Allow camera access if your phone asks, then tap the button to take the photo.")
    source = st.camera_input("Take a photo of your document")

if source is not None:
    file_bytes = source.getvalue()
    mime_type = source.type or "image/jpeg"

    if mime_type.startswith("image/"):
        st.image(file_bytes, caption="Your document", use_container_width=True)
    else:
        st.info(f"📄 PDF uploaded: {source.name}")

    if st.button("✨ Explain this document", type="primary"):
        # Clear any older explanation so it never shows for a new file
        st.session_state.pop("result", None)
        reset_guide()
        with st.spinner("Reading your document..."):
            try:
                result = ask_gemini(
                    client, file_bytes, mime_type, build_prompt(language, level)
                )
                if is_not_document(result):
                    st.warning("⚠️ " + NOT_DOC_MESSAGE)
                else:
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

    # Step-by-step form filling helper
    render_guide(client, language)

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
                    f"say so. If the question is not about this document, say "
                    f"that you can only answer questions about the document."
                    f"\n\nQuestion: {question}"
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