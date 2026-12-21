# AI Recruitment System (Prototype)

Live app: **https://ai-recruiting-system.vercel.app**

Evidence-based recruitment decision-support system. It extracts resume content, collects GitHub/profile evidence, compares documented skills to job requirements, and generates an explainable assessment for **human review**.

> Important: This system does **not** auto-reject or auto-select candidates. Outputs are decision support only.

## Stack (this implementation)
- **Frontend:** React + Vite + Tailwind CSS
- **Backend:** Python + FastAPI
- **Database:** SQLite by default (easy local run), configurable to PostgreSQL via `DATABASE_URL`
- **Resume extraction:** PyMuPDF (PDF), python-docx (DOCX), optional Tesseract OCR for images
- **NLP:** rule-based skill/entity extraction (spaCy-compatible structure; uses spaCy model when installed)
- **Semantic matching:** Sentence Transformers (`all-MiniLM-L6-v2`) with lexical fallback
- **LLM report/questions:** OpenAI or Gemini (optional) with safe fallback when no key is configured
- **GitHub integration:** GitHub public REST API
- **Auth:** JWT endpoints included (`/api/auth/register`, `/api/auth/login`)

## Project structure
```text
AI-Recruiting-System/
├── api/                    # Vercel Python entry
├── backend/                # FastAPI app + AI modules
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── resume_parser.py
│   ├── skill_extractor.py
│   ├── github_analyzer.py
│   ├── profile_analyzer.py
│   ├── matching_engine.py
│   ├── report_generator.py
│   └── interview_generator.py
├── frontend/               # React + Tailwind UI
├── tests/
├── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## Run locally (recommended)
### 1) Backend
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # then set OPENAI_API_KEY if you want LLM reports
uvicorn backend.main:app --reload --port 8000
```

### 2) Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 (Vite proxies `/api` to FastAPI).

## Core API
- `POST /api/screen` (multipart): `name`, `email`, `github_url`, `linkedin_url`, `linkedin_profile_text`, `job_title`, `required_skills`, `resume` file � returns evidence-based CV review, verdict, and `cv_rating_out_of_10`
- `GET /api/candidates` � recruiter dashboard data
- `POST /api/interview/start` � start one-by-one AI interview chat for a screened candidate
- `POST /api/interview/chat` � submit an answer and receive the next question/score (minimum **8/10** to pass)
- `POST /api/interview/generate` � generate role-specific interview questions
- `POST /api/jobs`, `GET /api/jobs`
- `POST /api/auth/register`, `POST /api/auth/login`
- `GET /api/health`
## Notes / responsible use
- **LinkedIn:** no automated scraping. Provide a URL and/or authorized/profile-export text.
- **Evidence-based:** match scores show documented evidence and gaps; missing evidence != bad candidate.
- **Human review required:** UI and API include explicit decision-support disclaimers.
- **OCR:** image resumes require the Tesseract binary installed on the machine.

## Docker
```bash
docker compose up --build
```
(Uses Postgres + backend; serve frontend separately in dev or build into `frontend/dist`.)
