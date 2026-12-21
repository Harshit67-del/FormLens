
# 🔍 FormLens

> **See through the fine print.** Scan any form or document and understand it in simple words, in your own language.

🌐 **Live demo:** https://harshit67-del-formlens-app-qi08dy.streamlit.app/
---

## 😕 The problem

Government notices, bank forms, rental agreements, insurance papers and legal letters are full of complicated language. Many people struggle to understand them. As a result, they miss deadlines, overlook hidden charges, or sign things they don't fully understand. The language barrier makes it even harder for people who are not comfortable with English.

## 💡 The solution

**FormLens** lets anyone upload a document or take a photo of it. The app reads it with AI and explains it in plain, simple words, in the language the user chooses. It tells the user what the document is, what matters, what to do next, and what to watch out for.

## ✨ Features

- 📁 **Upload** a PNG, JPG, JPEG or PDF, or 📷 **take a photo** with the camera
- 🌍 **Explanations in 7 languages:** English, Hindi, Marathi, Gujarati, Tamil, Telugu and Bengali
- 🎚️ **Adjustable detail level:** very short, normal or detailed
- 🧾 **Clear structure** for every document:
  - 📄 What is this document?
  - 🔑 Key points
  - ✅ What you need to do
  - ⚠️ Watch out for (fees, penalties, deadlines, risky clauses)
  - 📖 Difficult words explained
- 💬 **Ask follow-up questions** about the document, such as "What is the last date to submit this?"
- ⬇️ **Download** the explanation as a text file
- 🧭 **Step-by-step form filling help:** FormLens asks simple questions one at a time and prepares your answers to copy onto the form
- 🔒 **Privacy warnings** for sensitive fields like ID numbers, PINs, and OTPs

## ⚙️ How it works

1. The user uploads a document or takes a photo.
2. The file is sent to the **Google Gemini** model, which reads the image or PDF directly (no separate OCR step).
3. Gemini returns an easy-to-read explanation in the chosen language.
4. The user can ask follow-up questions about the same document.

## 🛠️ Tech stack

| Part | Technology |
|------|------------|
| Language | Python |
| Web app | Streamlit |
| AI model | Google Gemini API (`google-genai`) |
| Development | GitHub Codespaces |

## ⚠️ Disclaimer

FormLens gives a simple explanation only. It is **not legal or financial advice**, and AI can make mistakes. For important decisions, always check with a qualified expert or the issuing office.

## 🔮 Future scope

- Highlight risky clauses and hidden charges in colour
- Read-aloud mode for people who find reading difficult
- A checklist of documents needed to fill a form
- More Indian languages
- A WhatsApp bot so people can send a photo and get an explanation

## 👤 Author

Built by **Harshit** for a hackathon.
