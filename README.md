# AI Recruiting System

Live app: **https://ai-recruiting-system.vercel.app**

Evidence-based AI recruitment decision-support system. It reviews a CV, rates it out of 10, and runs a one-question-at-a-time AI interview with a minimum **8/10** pass rule. A human recruiter makes the final decision; the system does not auto-reject or auto-select candidates.

## Tech Stack

- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy, JWT auth
- **Database:** SQLite by default, PostgreSQL-ready
- **AI/ML:** OpenAI GPT-4o-mini / Gemini, spaCy, Sentence Transformers (`all-MiniLM-L6-v2`)
- **CV parsing:** PyMuPDF, python-docx, Tesseract OCR
- **Evidence:** GitHub REST API, user-provided LinkedIn/profile text
- **Deployment:** Vercel, Docker

The app uses rule-based fallbacks when AI keys or heavy ML packages are unavailable.
