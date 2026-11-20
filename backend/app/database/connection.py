"""Database connection and session factory with PostgreSQL and SQLite fallback."""

import logging
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from backend.app.core.config import settings

logger = logging.getLogger("backend.database")

Base = declarative_base()


def get_engine():
    """Create database engine. Tries PostgreSQL, falls back to local SQLite for Windows resilience."""
    db_url = settings.DATABASE_URL
    try:
        # Check if Postgres is accessible; if not or if invalid, fallback safely to SQLite
        if "postgresql" in db_url:
            engine = create_engine(db_url, echo=False, pool_pre_ping=True)
            with engine.connect():
                logger.info("Connected to PostgreSQL database.")
                return engine
    except Exception as exc:
        logger.warning(f"PostgreSQL connection unavailable ({exc}). Using local SQLite database.")
    
    # SQLite local resilient fallback
    sqlite_url = f"sqlite:///{settings.SQLITE_DATABASE_PATH}"
    return create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False},
        echo=False,
    )


engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency injection session generator for FastAPI routes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
