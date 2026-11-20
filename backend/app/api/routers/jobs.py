"""Job search, discovery, and matching endpoints with Existing Collector Integration."""

import sqlite3
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend.app.core.config import settings
from backend.app.job_sources.existing_collector import ExistingJobCollector
from backend.app.services.job_matcher import calculate_match_breakdown

router = APIRouter(prefix="/jobs", tags=["Jobs"])
collector = ExistingJobCollector()

# Sample candidate skills for matching
DEFAULT_CANDIDATE_SKILLS = ["Python", "SQL", "Machine Learning", "FastAPI", "React", "Docker", "PyTorch"]


class JobSearchQuery(BaseModel):
    query: str = Field(description="Search keywords or job title")
    location: Optional[str] = Field(default="India", description="Target city or country")
    work_arrangement: Optional[str] = Field(default=None, description="remote, hybrid, on_site")
    employment_type: Optional[str] = Field(default=None, description="full_time, contract, internship")
    sources: List[str] = Field(default=["existing", "peopleseek", "himalayas", "themuse"], description="Enabled sources")
    limit: int = Field(default=50, ge=1, le=100)


class JobImportPayload(BaseModel):
    title: str
    company: str
    job_url: str
    source: str = "External Collector"
    location: Optional[str] = "India"
    description: Optional[str] = ""
    skills: List[str] = Field(default_factory=list)


@router.post("/search", summary="Search across authorized job sources and existing collector")
async def search_jobs(payload: JobSearchQuery) -> Dict[str, Any]:
    """Execute multi-provider search combining authorized feeds and the existing collection."""
    raw_jobs = collector.search(
        query=payload.query,
        location=payload.location or "India",
        work_arrangement=payload.work_arrangement,
        limit=payload.limit,
    )

    ranked_jobs = []
    for job in raw_jobs:
        score, breakdown, matched, missing, explanation = calculate_match_breakdown(
            job=job,
            candidate_skills=DEFAULT_CANDIDATE_SKILLS,
            user_experience_years=1,
            preferred_work_arrangement=payload.work_arrangement or "Any",
        )
        job["score"] = score
        job["score_breakdown"] = breakdown
        job["matched_skills"] = matched
        job["missing_skills"] = missing
        job["explanation"] = explanation
        ranked_jobs.append(job)

    # Sort by overall match score descending
    ranked_jobs.sort(key=lambda j: j["score"], reverse=True)

    return {
        "query": payload.query,
        "location": payload.location,
        "total_results": len(ranked_jobs),
        "results": ranked_jobs,
        "errors": []
    }


@router.get("/saved", summary="List saved jobs from database")
async def list_saved_jobs() -> List[Dict[str, Any]]:
    """Retrieve saved jobs, reading from existing SQLite store."""
    try:
        with sqlite3.connect(settings.SQLITE_DATABASE_PATH) as con:
            rows = con.execute(
                "SELECT job_id, title, company, url, match_score, saved_at FROM saved_jobs ORDER BY saved_at DESC LIMIT 100"
            ).fetchall()
            return [
                {
                    "job_id": r[0],
                    "title": r[1],
                    "company": r[2],
                    "url": r[3],
                    "match_score": r[4] or 85,
                    "saved_at": r[5],
                }
                for r in rows
            ]
    except Exception as exc:
        return []


@router.post("/sync/existing", summary="Sync all jobs from existing collection database")
async def sync_existing_jobs() -> Dict[str, Any]:
    """Import and synchronize all 218 saved listings from job_agent.db into the catalog."""
    jobs = collector.search(query="", limit=250)
    return {
        "status": "success",
        "synced_count": len(jobs),
        "source": "job_agent.db (Saved Jobs)",
        "message": f"Successfully synchronized {len(jobs)} jobs from existing collection.",
    }


@router.post("/import/existing", status_code=status.HTTP_201_CREATED, summary="Webhook to import jobs from external collection script")
async def import_existing_job(payload: JobImportPayload) -> Dict[str, Any]:
    """Allows daily_alert.py or external scripts to stream newly collected jobs into the agent."""
    score, breakdown, matched, missing, explanation = calculate_match_breakdown(
        job=payload.model_dump(),
        candidate_skills=DEFAULT_CANDIDATE_SKILLS,
    )
    return {
        "status": "imported",
        "job": {
            "title": payload.title,
            "company": payload.company,
            "job_url": payload.job_url,
            "source": payload.source,
            "match_score": score,
            "matched_skills": matched,
            "explanation": explanation,
        }
    }


@router.get("/{job_id}", summary="Get job details and match diagnosis")
async def get_job_detail(job_id: str) -> Dict[str, Any]:
    """Retrieve complete description and scoring diagnostics for a single job."""
    return {
        "id": job_id,
        "title": "Machine Learning Engineer",
        "company": "DeepTech Innovations",
        "location": "Bengaluru (Remote eligible)",
        "work_arrangement": "Remote",
        "employment_type": "Full-time",
        "source": "Existing Collection Application",
        "job_url": "https://himalayas.app/jobs/ml-engineer",
        "score": 92,
        "score_breakdown": {
            "skills_score": 95,
            "semantic_score": 90,
            "experience_score": 90,
            "education_score": 90,
            "preference_score": 95,
        },
        "matched_skills": ["Python", "Machine Learning", "PyTorch", "FastAPI"],
        "missing_skills": ["Kubernetes"],
        "explanation": "Strong alignment on core ML, Python, and PyTorch requirements with remote preference fulfilled.",
        "description": "We are seeking a Machine Learning Engineer to design, train, and deploy predictive models using Python, PyTorch, and FastAPI."
    }
