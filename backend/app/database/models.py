"""SQLAlchemy database models for AI Job Search Agent."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Numeric,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship

from backend.app.database.connection import Base


def utcnow_str():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(String(50), default=utcnow_str, nullable=False)

    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    original_filename = Column(String(255), nullable=False)
    storage_path = Column(String(512), nullable=False)
    file_type = Column(String(10), nullable=False)  # 'pdf' or 'docx'
    file_size_bytes = Column(Integer, nullable=False)
    raw_text = Column(Text, nullable=True)
    processing_status = Column(String(50), default="parsed", nullable=False)
    uploaded_at = Column(String(50), default=utcnow_str, nullable=False)

    user = relationship("User", back_populates="resumes")
    profile = relationship("CandidateProfile", back_populates="resume", uselist=False, cascade="all, delete-orphan")


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    resume_id = Column(String(36), ForeignKey("resumes.id", ondelete="CASCADE"), unique=True, nullable=False)
    summary = Column(Text, nullable=True)
    education = Column(JSON, default=list, nullable=False)
    experience = Column(JSON, default=list, nullable=False)
    projects = Column(JSON, default=list, nullable=False)
    desired_roles = Column(JSON, default=list, nullable=False)
    preferred_locations = Column(JSON, default=list, nullable=False)
    work_arrangement_preference = Column(String(50), default="Any", nullable=False)
    updated_at = Column(String(50), default=utcnow_str, nullable=False)

    resume = relationship("Resume", back_populates="profile")
    skills = relationship("CandidateSkill", back_populates="profile", cascade="all, delete-orphan")


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    profile_id = Column(String(36), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    skill_name = Column(String(100), nullable=False, index=True)
    skill_category = Column(String(100), nullable=True)

    profile = relationship("CandidateProfile", back_populates="skills")


class Job(Base):
    __tablename__ = "catalog_jobs"

    id = Column(String(64), primary_key=True)
    source = Column(String(100), nullable=False)
    source_job_id = Column(String(255), nullable=True)
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(255), nullable=False, index=True)
    location = Column(String(255), default="See listing", nullable=False)
    work_arrangement = Column(String(50), default="Not specified", nullable=False)
    employment_type = Column(String(50), default="Not specified", nullable=False)
    experience_required = Column(String(100), nullable=True)
    salary_min = Column(Numeric(12, 2), nullable=True)
    salary_max = Column(Numeric(12, 2), nullable=True)
    currency = Column(String(10), default="INR", nullable=False)
    description = Column(Text, nullable=False)
    skills = Column(JSON, default=list, nullable=False)
    job_url = Column(Text, nullable=False)
    content_hash = Column(String(64), unique=True, nullable=False, index=True)
    posted_at = Column(String(50), nullable=True)
    collected_at = Column(String(50), default=utcnow_str, nullable=False)


class Application(Base):
    __tablename__ = "candidate_applications"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    job_id = Column(String(64), nullable=False)
    job_title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    status = Column(String(50), default="applied", nullable=False)  # saved, applied, interviewing, offered, rejected
    applied_at = Column(String(50), default=utcnow_str, nullable=False)
    notes = Column(Text, nullable=True)
    updated_at = Column(String(50), default=utcnow_str, nullable=False)

    user = relationship("User", back_populates="applications")
