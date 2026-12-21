# AI Recruitment System

Live app: <https://ai-recruiting-system.vercel.app/>

A decision-support recruiting workflow: pick one of 40+ CSE roles, upload a CV, add your GitHub/LinkedIn/portfolio, get an evidence-based CV review and a step-by-step CV → GitHub → LinkedIn identity check, then (only after the 80% gates pass) take a timed AI interview.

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

- **CSE role catalog:** `GET /api/roles` returns grouped roles (frontend, backend, full-stack, mobile, systems/graphics, DevOps/SRE/cloud/DBA, data/ML/LLM/research, security, QA/SDET, embedded/IoT/VLSI/robotics, technical PM/FinTech/recruiter/SEO/growth/UI-UX) with descriptions and recommended skills. Selecting a role auto-fills the required skills.
- **Identity gate:** the submitted name/email, the CV, the GitHub profile and the LinkedIn profile are checked step by step (Application → CV → GitHub → LinkedIn → Portfolio). A contradiction returns an error and stops the application before the interview. GitHub lookups can be rate-limited; set `GITHUB_TOKEN` for a higher limit.
- **80% interview-prep gate:** interview prep unlocks only when the weighted identity verification score **and** the CV score are each at least 80%. The UI shows each check and the reason when locked; the server enforces the same rule on `/api/interview/*` and on the `interview` status change.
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
