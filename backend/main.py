from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List
import json
import os
import time

from .database import Base, engine, get_db
from . import models, schemas, auth
from .resume_parser import extract_resume_text
from .identity_verifier import verify_identity, extract_links
from .skill_extractor import extract_skills_and_entities
from .github_analyzer import analyze_github
from .profile_analyzer import analyze_profile
from .matching_engine import semantic_match
from .report_generator import generate_ai_report
from .interview_generator import generate_interview_questions, next_interview_turn, first_interview_question
from .roles import ROLE_GROUPS, role_titles, role_by_title
from .config import settings

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _interview_eligibility(candidate) -> dict:
    """Step-by-step gate for interview prep: identity + 80% score required."""
    details = candidate.identity_details or {}
    identity_score = float(details.get("verification_score") or 0)
    assessment = candidate.assessment
    try:
        overall_score = float(assessment.overall_score or 0) if assessment else 0.0
    except (TypeError, ValueError):
        overall_score = 0.0
    required = int(settings.interview_min_score_percent or 80)
    identity_required = int(details.get("required_score") or settings.identity_min_score_percent or 80)

    reasons = []
    if not candidate.identity_verified or not details.get("verified"):
        reasons.append("identity verification failed")
    if identity_score < identity_required:
        reasons.append(
            f"identity check score {identity_score:.0f}% is below the required {identity_required}%"
        )
    if overall_score < required:
        reasons.append(f"CV score {overall_score:.0f}% is below the required {required}%")

    return {
        "eligible": not reasons,
        "reasons": reasons,
        "identity_score": round(identity_score),
        "identity_required": identity_required,
        "overall_score": round(overall_score),
        "required_percent": required,
    }


def _require_verified(candidate) -> None:
    """Block the interview round unless every gate passes."""
    gate = _interview_eligibility(candidate)
    if not gate["eligible"]:
        raise HTTPException(
            status_code=403,
            detail="Interview prep is locked: " + "; ".join(gate["reasons"]) + ".",
        )


def _interview_deadline() -> tuple:
    now = time.time()
    limit = int(settings.answer_time_limit_seconds or 15)
    return now, round(now + limit, 3), limit


@app.get("/api/health")
def health():
    return {"status": "ok", "service": settings.app_name}


# -------------------- CSE role catalog --------------------
@app.get("/api/roles")
def list_roles():
    return {"groups": ROLE_GROUPS, "titles": role_titles()}


# -------------------- Auth (JWT) --------------------
@app.post("/api/auth/register", response_model=schemas.UserOut)
def register(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = models.User(email=payload.email.lower(), name=payload.name, hashed_password=auth.hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/auth/login", response_model=schemas.Token)
def login(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    # accepts email+password (name ignored) for simplicity
    user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if not user or not auth.verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = auth.create_access_token({"sub": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}


# -------------------- Jobs --------------------
@app.post("/api/jobs", response_model=schemas.JobOut)
def create_job(payload: schemas.JobCreate, db: Session = Depends(get_db), user=Depends(auth.require_user)):
    job = models.Job(**payload.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@app.get("/api/jobs", response_model=List[schemas.JobOut])
def list_jobs(db: Session = Depends(get_db)):
    return db.query(models.Job).order_by(models.Job.created_at.desc()).all()


# -------------------- Core: screen candidate --------------------
@app.post("/api/screen")
async def screen_candidate(
    name: str = Form(...),
    email: str = Form(""),
    github_url: str = Form(""),
    linkedin_url: str = Form(""),
    portfolio_url: str = Form(""),
    linkedin_profile_text: str = Form(""),
    job_title: str = Form("Junior Software Engineer"),
    required_skills: str = Form(""),  # comma-separated or JSON list
    job_id: Optional[int] = Form(None),
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(auth.require_user),
):
    # Parse required skills
    req_skills = []
    if required_skills.strip():
        try:
            parsed = json.loads(required_skills)
            if isinstance(parsed, list):
                req_skills = [str(x).strip() for x in parsed if str(x).strip()]
        except Exception:
            req_skills = [s.strip() for s in required_skills.split(",") if s.strip()]

    # 1) Resume extraction
    extracted_file = await extract_resume_text(resume)
    resume_text = extracted_file.get("text", "")

    # 2) NLP skill/entity extraction
    extracted = extract_skills_and_entities(resume_text)
    extracted["resume_extraction"] = {
        "filename": resume.filename,
        "method": extracted_file.get("method"),
        "warning": extracted_file.get("warning", ""),
        "chars_extracted": len(resume_text),
    }
    extracted["portfolio_links"] = extract_links(resume_text, "portfolio")

    # 3) External evidence (GitHub + LinkedIn authorized/manual)
    github = await analyze_github(github_url)
    profile = analyze_profile(linkedin_url, linkedin_profile_text)

    # 3b) Identity gate: CV, email, GitHub and LinkedIn must describe one person.
    #     A mismatch stops the workflow here — no assessment is saved and the
    #     candidate never reaches the interview round.
    identity = verify_identity(
        name=name,
        email=email,
        github_url=github_url,
        linkedin_url=linkedin_url,
        portfolio_url=portfolio_url,
        resume_text=resume_text,
        github_evidence=github,
        linkedin_evidence=profile,
        min_verification_score=settings.identity_min_score_percent,
    )
    if not identity["verified"]:
        raise HTTPException(status_code=400, detail=identity["summary"])

    # 4) Semantic matching
    match = semantic_match(req_skills, extracted.get("skills", []), resume_text, github)

    # 5) Evidence-based AI report (LLM or safe fallback)
    report = await generate_ai_report(name, job_title, extracted, github, profile, match)

    # 6) Save candidate + assessment
    candidate = models.Candidate(
        job_id=job_id,
        name=name,
        email=email,
        github_url=github_url,
        linkedin_url=linkedin_url,
        portfolio_url=portfolio_url,
        resume_filename=resume.filename or "",
        resume_text=resume_text[:20000],
        status="new",
        identity_verified=True,
        identity_details=identity,
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    overall = report.get("overall_score", match.get("overall_match_percent", 0))
    try:
        overall = float(overall)
    except Exception:
        overall = float(match.get("overall_match_percent", 0) or 0)
    assessment = models.Assessment(
        candidate_id=candidate.id,
        extracted=extracted,
        evidence={"github": github, "linkedin": profile, "identity": identity},
        match=match,
        overall_score=overall,
        recommendation=report.get("recommendation", "Needs human review"),
        summary=report.get("summary", ""),
        flags=report.get("gaps", []),
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    return {
        "candidate": {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "github_url": candidate.github_url,
            "linkedin_url": candidate.linkedin_url,
            "portfolio_url": candidate.portfolio_url,
            "resume_filename": candidate.resume_filename,
            "status": candidate.status,
            "identity_verified": candidate.identity_verified,
        },
        "extracted": extracted,
        "evidence": {"github": github, "linkedin": profile, "identity": identity},
        "identity": identity,
        "role": role_by_title(job_title),
        "match": match,
        "report": report,
        "eligibility": _interview_eligibility(candidate),
        "disclaimer": "Decision-support only. No automatic rejection or selection was performed. A human recruiter should review the evidence."
    }


# -------------------- Candidates / dashboard --------------------
@app.get("/api/candidates")
def list_candidates(db: Session = Depends(get_db), user=Depends(auth.require_user)):
    rows = db.query(models.Candidate).order_by(models.Candidate.created_at.desc()).all()
    out = []
    for c in rows:
        a = c.assessment
        out.append({
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "github_url": c.github_url,
            "linkedin_url": c.linkedin_url,
            "portfolio_url": c.portfolio_url,
            "resume_filename": c.resume_filename,
            "status": c.status,
            "identity_verified": bool(c.identity_verified and (c.identity_details or {}).get("verified")),
            "identity_score": (c.identity_details or {}).get("verification_score", 0),
            "eligibility": _interview_eligibility(c),
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "assessment": {
                "overall_score": a.overall_score,
                "recommendation": a.recommendation,
                "summary": a.summary,
                "match": a.match,
                "extracted": a.extracted,
                "evidence": a.evidence,
                "flags": a.flags,
            } if a else None
        })
    return out


@app.get("/api/candidates/{candidate_id}")
def get_candidate(candidate_id: int, db: Session = Depends(get_db), user=Depends(auth.require_user)):
    c = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    a = c.assessment
    return {
        "id": c.id, "name": c.name, "email": c.email, "github_url": c.github_url, "linkedin_url": c.linkedin_url,
        "portfolio_url": c.portfolio_url,
        "resume_filename": c.resume_filename, "status": c.status,
        "identity_verified": bool(c.identity_verified and (c.identity_details or {}).get("verified")),
        "identity": c.identity_details,
        "identity_score": (c.identity_details or {}).get("verification_score", 0),
        "eligibility": _interview_eligibility(c),
        "resume_text_preview": (c.resume_text or "")[:2000],
        "assessment": {
            "overall_score": a.overall_score,
            "recommendation": a.recommendation,
            "summary": a.summary,
            "match": a.match,
            "extracted": a.extracted,
            "evidence": a.evidence,
            "flags": a.flags,
        } if a else None
    }


@app.patch("/api/candidates/{candidate_id}/status")
def update_status(candidate_id: int, status: str = Form(...), db: Session = Depends(get_db), user=Depends(auth.require_user)):
    c = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if status == "interview":
        _require_verified(c)
    c.status = status
    db.commit()
    return {"ok": True, "status": c.status}


# -------------------- Interview question generator --------------------
@app.post("/api/interview/generate")
async def interview_generate(
    candidate_id: int = Form(...),
    db: Session = Depends(get_db),
    user=Depends(auth.require_user),
):
    c = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if not c or not c.assessment:
        raise HTTPException(status_code=404, detail="Candidate or assessment not found")
    _require_verified(c)
    a = c.assessment
    job_title = c.job.title if c.job else "the target role"
    required = (a.match or {}).get("required_skills") or []
    questions = await generate_interview_questions(job_title, required, a.extracted or {}, a.match or {})
    # store
    for q in questions:
        db.add(models.InterviewQuestion(candidate_id=c.id, question=q["question"], category=q.get("category","technical"), rationale=q.get("rationale","")))
    db.commit()
    return {"candidate_id": c.id, "questions": questions}


@app.post("/api/interview/start")
async def interview_start(
    candidate_id: int = Form(...),
    db: Session = Depends(get_db),
    user=Depends(auth.require_user),
):
    c = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if not c or not c.assessment:
        raise HTTPException(status_code=404, detail="Candidate or assessment not found")
    _require_verified(c)
    a = c.assessment
    job_title = c.job.title if c.job else "the target role"
    required = (a.match or {}).get("required_skills") or (a.extracted or {}).get("skills") or []
    q = first_interview_question(job_title, required, a.extracted or {})
    started_at, deadline, limit = _interview_deadline()
    return {
        "candidate_id": c.id,
        "job_title": job_title,
        "question": q,
        "question_number": 1,
        "total_questions": 5,
        "time_limit_seconds": limit,
        "question_started_at": started_at,
        "deadline": deadline,
        "pass_rule": f"Minimum 8/10 required to pass the interview. Answer each question within {limit} seconds."
    }


@app.post("/api/interview/chat")
async def interview_chat(payload: dict, db: Session = Depends(get_db), user=Depends(auth.require_user)):
    candidate_id = int(payload.get("candidate_id") or 0)
    history = payload.get("history") or []
    answer = str(payload.get("answer") or "").strip()
    timed_out = bool(payload.get("timed_out"))
    try:
        deadline = float(payload.get("deadline"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Interview timer data is missing. Restart the interview and try again.")
    if not candidate_id:
        raise HTTPException(status_code=400, detail="candidate_id is required")
    if not answer and not timed_out:
        raise HTTPException(status_code=400, detail="An answer is required before the 15-second timer expires.")
    c = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if not c or not c.assessment:
        raise HTTPException(status_code=404, detail="Candidate or assessment not found")
    _require_verified(c)
    # Server-side enforcement: the client cannot grant itself extra time.
    if time.time() > deadline + 0.75:
        timed_out = True
        answer = ""
    limit = int(settings.answer_time_limit_seconds or 15)
    a = c.assessment
    job_title = c.job.title if c.job else "the target role"
    required = (a.match or {}).get("required_skills") or (a.extracted or {}).get("skills") or []
    result = await next_interview_turn(
        job_title, required, a.extracted or {}, a.match or {}, history, answer,
        timed_out=timed_out, time_limit_seconds=limit,
    )
    # store latest Q/A for record
    last_q = next((m.get("content") for m in reversed(history) if m.get("role") == "assistant"), None)
    if last_q:
        timeout_note = " ANSWER TIMED OUT (15-second limit)." if timed_out else ""
        db.add(models.InterviewQuestion(
            candidate_id=c.id,
            question=last_q,
            category="interview",
            rationale=f"Candidate answer score: {result.get('answer_score_out_of_10','-')}/10. {result.get('evaluation','')}{timeout_note}",
        ))
        db.commit()
    result["time_limit_seconds"] = limit
    if not result.get("done"):
        _, result["deadline"], _ = _interview_deadline()
        result["question_started_at"] = time.time()
    return result


@app.get("/api/interview/{candidate_id}")
def interview_list(candidate_id: int, db: Session = Depends(get_db), user=Depends(auth.require_user)):
    qs = db.query(models.InterviewQuestion).filter(models.InterviewQuestion.candidate_id == candidate_id).order_by(models.InterviewQuestion.created_at.asc()).all()
    return [{"id": q.id, "question": q.question, "category": q.category, "rationale": q.rationale} for q in qs]


# -------------------- Serve frontend build (for simple deploy) --------------------
FRONTEND_DIST = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
if os.path.isdir(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
