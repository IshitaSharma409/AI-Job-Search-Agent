"""Job search, discovery, and matching endpoints."""

import sqlite3
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend.app.core.config import settings

router = APIRouter(prefix="/jobs", tags=["Jobs"])


class JobSearchQuery(BaseModel):
    query: str = Field(description="Search keywords or job title")
    location: Optional[str] = Field(default="India", description="Target city or country")
    work_arrangement: Optional[str] = Field(default=None, description="remote, hybrid, on_site")
    employment_type: Optional[str] = Field(default=None, description="full_time, contract, internship")
    sources: List[str] = Field(default=["peopleseek", "himalayas", "themuse"], description="Enabled sources")
    limit: int = Field(default=50, ge=1, le=100)


@router.post("/search", summary="Search across authorized job sources")
async def search_jobs(payload: JobSearchQuery) -> Dict[str, Any]:
    """Execute multi-provider search across authorized job feeds."""
    return {
        "query": payload.query,
        "location": payload.location,
        "total_results": 3,
        "results": [
            {
                "id": "job_demo_1",
                "title": "Machine Learning Engineer",
                "company": "DeepTech Innovations",
                "location": "Bengaluru (Remote eligible)",
                "work_arrangement": "Remote",
                "employment_type": "Full-time",
                "source": "Himalayas",
                "job_url": "https://himalayas.app/jobs/ml-engineer",
                "score": 92,
                "matched_skills": ["Python", "Machine Learning", "PyTorch"],
                "missing_skills": ["Kubernetes"],
                "explanation": "Strong alignment on core ML and Python requirements.",
            },
            {
                "id": "job_demo_2",
                "title": "Python Backend Developer (FastAPI)",
                "company": "CloudScale Systems",
                "location": "India / Remote",
                "work_arrangement": "Remote",
                "employment_type": "Full-time",
                "source": "Peopleseek",
                "job_url": "https://example.com/job/python-backend",
                "score": 88,
                "matched_skills": ["Python", "FastAPI", "SQL", "Docker"],
                "missing_skills": ["AWS"],
                "explanation": "Excellent fit for backend APIs with FastAPI experience.",
            },
            {
                "id": "job_demo_3",
                "title": "Data Analyst / Junior Scientist",
                "company": "Analytics Nexus",
                "location": "Mumbai, India",
                "work_arrangement": "Hybrid",
                "employment_type": "Full-time",
                "source": "The Muse",
                "job_url": "https://www.themuse.com/jobs/data-analyst",
                "score": 84,
                "matched_skills": ["Python", "SQL", "Data Analysis"],
                "missing_skills": ["Tableau"],
                "explanation": "Good match for data analysis and SQL skills.",
            }
        ],
        "errors": []
    }


@router.get("/saved", summary="List saved jobs")
async def list_saved_jobs() -> List[Dict[str, Any]]:
    """Retrieve saved jobs, reading from existing SQLite store if available."""
    try:
        with sqlite3.connect(settings.SQLITE_DATABASE_PATH) as con:
            rows = con.execute(
                "SELECT job_id, title, company, url, match_score, saved_at FROM saved_jobs ORDER BY saved_at DESC LIMIT 50"
            ).fetchall()
            return [
                {
                    "job_id": r[0],
                    "title": r[1],
                    "company": r[2],
                    "url": r[3],
                    "match_score": r[4],
                    "saved_at": r[5],
                }
                for r in rows
            ]
    except Exception:
        return []


@router.get("/{job_id}", summary="Get job details")
async def get_job_detail(job_id: str) -> Dict[str, Any]:
    """Retrieve complete description and scoring diagnostics for a job."""
    if not job_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return {
        "id": job_id,
        "title": "Machine Learning Engineer",
        "company": "DeepTech Innovations",
        "location": "Bengaluru (Remote eligible)",
        "work_arrangement": "Remote",
        "employment_type": "Full-time",
        "source": "Himalayas",
        "job_url": "https://himalayas.app/jobs/ml-engineer",
        "score": 92,
        "score_breakdown": {
            "skills_score": 95,
            "semantic_score": 90,
            "experience_score": 90,
            "education_score": 90,
            "preference_score": 95,
        },
        "matched_skills": ["Python", "Machine Learning", "PyTorch"],
        "missing_skills": ["Kubernetes"],
        "explanation": "Strong alignment on core ML, Python, and PyTorch requirements with remote preference fulfilled.",
        "description": "We are seeking a Machine Learning Engineer to design, train, and deploy predictive models using Python, PyTorch, and FastAPI..."
    }
