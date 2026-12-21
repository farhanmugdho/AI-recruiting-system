from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    app_name: str = "AI Recruitment System"
    database_url: str = os.environ.get("DATABASE_URL") or (
        "sqlite:////tmp/ai_recruitment.db" if os.environ.get("VERCEL") else "sqlite:///./ai_recruitment.db"
    )
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    github_token: Optional[str] = None
    llm_provider: str = "openai"  # openai | gemini
    llm_model: str = "gpt-4o-mini"
    answer_time_limit_seconds: int = 15  # hard limit for each interview answer
    identity_min_score_percent: int = 80  # minimum step-by-step verification score
    interview_min_score_percent: int = 80  # minimum CV score to unlock interview prep

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
