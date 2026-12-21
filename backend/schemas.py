from pydantic import BaseModel
from typing import Optional, List, Any


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: str
    name: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str

    class Config:
        from_attributes = True


class JobCreate(BaseModel):
    title: str
    department: str = ""
    experience_level: str = "0-2 years"
    description: str = ""
    required_skills: List[str] = []


class JobOut(JobCreate):
    id: int

    class Config:
        from_attributes = True


class CandidateOut(BaseModel):
    id: int
    name: str
    email: str
    github_url: str
    linkedin_url: str
    portfolio_url: str = ""
    identity_verified: bool = False
    resume_filename: str
    status: str
    job_id: Optional[int] = None
    assessment: Optional[Any] = None

    class Config:
        from_attributes = True
