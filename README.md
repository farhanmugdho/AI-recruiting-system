# AI Recruitment System

Live app: <https://ai-recruiting-system.vercel.app/>

A decision-support recruiting workflow: upload a CV, add your GitHub/LinkedIn/portfolio, get an evidence-based CV review, then (after identity verification) take a timed AI interview.

## Stack

| Layer | Tools |
| --- | --- |
| Backend | Python 3, FastAPI, Pydantic, SQLAlchemy, SQLite/PostgreSQL, httpx |
| AI | OpenAI / Gemini (optional; rule-based fallback included) |
| Frontend | React, Vite, JavaScript/JSX, Tailwind CSS |
| Parsing | PyMuPDF, python-docx, Pillow + Tesseract (OCR) |
| Checks | GitHub REST API / public profile, user-provided LinkedIn summary, identity cross-checks |
| Deploy | Vercel (`api/index.py` serverless function + static Vite build), Docker Compose |

## Screening rules

- **Identity gate:** the submitted name/email, the CV, the GitHub profile and the LinkedIn profile must describe the same person. A mismatch returns an error and the candidate does **not** advance to the interview round. GitHub lookups can be rate-limited; set `GITHUB_TOKEN` for a higher limit.
- **Portfolio:** optional URL in the application; it is recorded on the CV review and its links in the CV are detected too.
- **Interview:** 5 questions, **15 seconds per answer** (enforced in the UI and on the server). A timed-out answer scores 0. Passing requires at least 8/10.

## Run locally

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
# in another terminal
cd frontend && npm install && npm run dev
```

Copy `.env.example` to `.env` and add API keys as needed. never commit `.env`.
