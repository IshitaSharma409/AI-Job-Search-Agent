"""Application settings loaded from environment variables and .env file."""

from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Path to project root where .env resides
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Application configuration settings."""
    
    # Application details
    APP_NAME: str = "AI Job Search Agent"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    
    # Server and CORS
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]
    
    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars-long!"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    
    # Database
    DATABASE_URL: str = "postgresql+pg8000://postgres:postgres@localhost:5432/job_agent"
    SQLITE_DATABASE_PATH: str = "job_agent.db"
    
    # AI & LLM (Groq)
    GROQ_API_KEY: str = Field(default="", description="Groq API key for structured evaluation")
    GROQ_MODEL: str = "openai/gpt-oss-20b"
    
    # File Storage
    UPLOAD_DIRECTORY: str = "private_uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    
    # Job Source Credentials
    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""
    THEMUSE_API_KEY: str = ""
    
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> List[str]:
        """Combine configured origin with default origins list without duplicates."""
        origins = set(self.ALLOWED_ORIGINS)
        if self.FRONTEND_ORIGIN:
            origins.add(self.FRONTEND_ORIGIN)
        return list(origins)


settings = Settings()
