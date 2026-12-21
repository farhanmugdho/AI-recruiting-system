from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="recruiter")
    created_at = Column(DateTime, default=datetime.utcnow)


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    department = Column(String(255), default="")
    experience_level = Column(String(100), default="")
    description = Column(Text, default="")
    required_skills = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    candidates = relationship("Candidate", back_populates="job")


class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), default="")
    github_url = Column(String(500), default="")
    linkedin_url = Column(String(500), default="")
    portfolio_url = Column(String(500), default="")
    resume_filename = Column(String(255), default="")
    resume_text = Column(Text, default="")
    status = Column(String(50), default="new")  # new, reviewed, interview, hold
    identity_verified = Column(Boolean, default=False)
    identity_details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("Job", back_populates="candidates")
    assessment = relationship("Assessment", back_populates="candidate", uselist=False)
    interviews = relationship("InterviewQuestion", back_populates="candidate")


class Assessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), unique=True)
    extracted = Column(JSON, default=dict)  # skills, education, projects, etc.
    evidence = Column(JSON, default=dict)    # github/profile evidence
    match = Column(JSON, default=dict)       # requirement match details
    overall_score = Column(Float, default=0.0)
    recommendation = Column(String(100), default="Needs human review")
    summary = Column(Text, default="")
    flags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="assessment")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"))
    question = Column(Text, nullable=False)
    category = Column(String(100), default="technical")
    rationale = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="interviews")
