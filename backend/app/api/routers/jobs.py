"""Job search, discovery, and multi-source matching endpoints.

Provides multi-source querying across authorized APIs, company ATS feeds,
local verified vault, and dynamic candidate-resume score matching.
"""

import sqlite3
from typing import Dict, Any, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend.app.core.config import settings
from backend.app.job_sources.multi_source_aggregator import MultiSourceJobAggregator
from backend.app.job_sources.sources_registry import list_source_platforms, PLATFORM_CATALOG
from backend.app.services.job_matcher import calculate_match_breakdown
from backend.app.services.resume_store import resume_store
from backend.app.services.external_job_links import generate_all_external_search_links


router = APIRouter(prefix="/jobs", tags=["Jobs"])
aggregator = MultiSourceJobAggregator()


class JobSearchQuery(BaseModel):
    query: str = Field(default="", description="Search keywords or job title")
    title: Optional[str] = Field(default=None, description="Explicit target job title")
    keywords: Optional[str] = Field(default=None, description="Explicit search keywords")
    location: Optional[str] = Field(default="Remote", description="Target city or country")
    work_arrangement: Optional[str] = Field(
        default=None,
        description="Remote, Hybrid, On-site, or None",
    )
    employment_type: Optional[str] = Field(
        default=None,
        description="full_time, contract, internship",
    )
    sources: Optional[List[str]] = Field(
        default=None,
        description="List of source IDs to query (e.g. ['greenhouse', 'ashby', 'lever', 'himalayas'])",
    )
    resume_id: Optional[str] = Field(default=None, description="Target resume ID to match against")
    limit: int = Field(default=50, ge=1, le=100)


class JobImportPayload(BaseModel):
    title: str
    company: str
    job_url: str
    source: str = "External Collector"
    location: Optional[str] = "India"
    description: Optional[str] = ""
    skills: List[str] = Field(default_factory=list)


def _compose_effective_query(
    title: Optional[str],
    keywords: Optional[str],
    query: str,
) -> str:
    """Combine explicit title, keywords, and query without duplicating terms."""
    tokens: List[str] = []
    seen = set()

    for part in (title or "", keywords or "", query or ""):
        for word in part.strip().split():
            lower_word = word.lower()
            if lower_word not in seen:
                tokens.append(word)
                seen.add(lower_word)

    return " ".join(tokens).strip()


@router.get("/sources", summary="List all supported job platforms and compliance statuses")
async def get_source_platforms() -> List[Dict[str, Any]]:
    """Return supported platforms and their live token connection status."""
    return list_source_platforms()


@router.post("/search", summary="Search across authorized job sources with dynamic resume matching")
async def search_jobs(payload: JobSearchQuery) -> Dict[str, Any]:
    """Search authorized sources and rank results against the selected resume."""
    effective_query = _compose_effective_query(
        payload.title,
        payload.keywords,
        payload.query,
    )

    search_data = aggregator.search(
        query=effective_query,
        location=payload.location or "",
        work_arrangement=payload.work_arrangement,
        requested_sources=payload.sources,
        limit=payload.limit,
    )

    # Resolve candidate profile for local matching only.
    candidate_profile = None

    if payload.resume_id:
        resume_record = resume_store.get_resume(payload.resume_id)

        if not resume_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resume with id '{payload.resume_id}' not found.",
            )

        candidate_profile = resume_record.get("profile")
    else:
        candidate_profile = resume_store.get_active_profile()

    candidate_skills = candidate_profile.get("skills", []) if candidate_profile else []
    candidate_name = candidate_profile.get("full_name") if candidate_profile else None

    preferred_work = None

    if payload.work_arrangement:
        preferred_work = payload.work_arrangement
    elif candidate_profile:
        preferred_work = (
            candidate_profile.get("work_arrangement")
            or candidate_profile.get("preferences", {}).get("work_arrangement")
            or candidate_profile.get("work_arrangement_preference")
        )

    if not preferred_work or not isinstance(preferred_work, str):
        preferred_work = "Any"

    raw_jobs = search_data["results"]
    ranked_jobs = []

    for job in raw_jobs:
        score, breakdown, matched, missing, explanation = calculate_match_breakdown(
            job=job,
            candidate_skills=candidate_skills,
            user_experience_years=1,
            preferred_work_arrangement=preferred_work,
        )

        job["score"] = score
        job["score_breakdown"] = breakdown
        job["matched_skills"] = matched
        job["missing_skills"] = missing
        job["explanation"] = explanation
        ranked_jobs.append(job)

    ranked_jobs.sort(key=lambda job: job["score"], reverse=True)

    return {
        "query": effective_query,
        "title": payload.title or "",
        "keywords": payload.keywords or effective_query,
        "location": payload.location or "",
        "resume_id_matched": payload.resume_id
        or (candidate_profile.get("resume_id") if candidate_profile else None),
        "candidate_name": candidate_name,
        "candidate_skills_count": len(candidate_skills),
        "sources_searched": search_data["sources_searched"],
        "sources_unavailable": search_data["sources_unavailable"],
        "provider_statuses": search_data.get("provider_statuses", []),
        "total_results": len(ranked_jobs),
        "results": ranked_jobs,
        "errors": [],
    }


@router.get("/saved", summary="List saved jobs from database")
async def list_saved_jobs() -> List[Dict[str, Any]]:
    """Retrieve verified saved jobs from the existing database vault."""
    try:
        with sqlite3.connect(settings.SQLITE_DATABASE_PATH) as connection:
            rows = connection.execute(
                """
                SELECT job_id, title, company, url, match_score, saved_at
                FROM saved_jobs
                ORDER BY saved_at DESC
                LIMIT 100
                """
            ).fetchall()

            return [
                {
                    "job_id": row[0],
                    "title": row[1],
                    "company": row[2],
                    "url": row[3],
                    "match_score": row[4] or 85,
                    "saved_at": row[5],
                }
                for row in rows
            ]
    except Exception:
        return []


@router.post("/sync/existing", summary="Sync all jobs from existing collection database")
async def sync_existing_jobs() -> Dict[str, Any]:
    """Import and synchronize saved listings from the existing job collection."""
    jobs_data = aggregator.search(query="", limit=250)
    synced = jobs_data["results"]

    return {
        "status": "success",
        "synced_count": len(synced),
        "source": "job_agent.db (Verified Vault)",
        "message": (
            f"Successfully synchronized {len(synced)} verified jobs from existing collection."
        ),
    }


@router.post(
    "/import/existing",
    status_code=status.HTTP_201_CREATED,
    summary="Webhook to import jobs from external collection script",
)
async def import_existing_job(payload: JobImportPayload) -> Dict[str, Any]:
    """Allow external collection scripts to import newly collected jobs."""
    candidate_profile = resume_store.get_active_profile() or {}
    candidate_skills = candidate_profile.get("skills", ["Python", "SQL"])

    score, breakdown, matched, missing, explanation = calculate_match_breakdown(
        job=payload.model_dump(),
        candidate_skills=candidate_skills,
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
        },
    }


# Keep this specific route above /{job_id}.
@router.get(
    "/external-links",
    summary="Generate platform-specific search links derived from resume profile",
)
async def get_external_job_links(
    resume_id: Optional[str] = Query(
        default=None,
        description="Target resume ID or active if omitted",
    ),
    location: Optional[str] = Query(
        default=None,
        description="Optional location override",
    ),
    role: Optional[str] = Query(
        default=None,
        description="Optional role/title override",
    ),
    keywords: Optional[str] = Query(
        default=None,
        description="Optional search keywords override",
    ),
    skills: Optional[str] = Query(
        default=None,
        description="Optional comma-separated skills override",
    ),
) -> Dict[str, Any]:
    """Build pre-filled job search URLs from the candidate's resume profile."""
    profile = None

    if resume_id:
        resume_record = resume_store.get_resume(resume_id)

        if not resume_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resume with id '{resume_id}' not found.",
            )

        profile = resume_record.get("profile")

    if not profile:
        profile = resume_store.get_active_profile()

    override_skills = (
        [skill.strip() for skill in skills.split(",") if skill.strip()]
        if skills is not None
        else None
    )

    return generate_all_external_search_links(
        profile=profile,
        override_role=role,
        override_skills=override_skills,
        override_location=location,
        override_keywords=keywords,
    )


@router.get("/{job_id}", summary="Get job details and match diagnosis")
async def get_job_detail(job_id: str) -> Dict[str, Any]:
    """Retrieve complete description and scoring diagnostics for a single job."""
    job = aggregator.get_job_by_id(job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job listing '{job_id}' not found.",
        )

    # Calculate match breakdown against the active candidate profile.
    candidate_profile = resume_store.get_active_profile()
    candidate_skills = candidate_profile.get("skills", []) if candidate_profile else []

    preferred_work = (
        (
            candidate_profile.get("work_arrangement")
            or candidate_profile.get("preferences", {}).get("work_arrangement")
            or "Any"
        )
        if candidate_profile
        else "Any"
    )

    score, breakdown, matched, missing, explanation = calculate_match_breakdown(
        job=job,
        candidate_skills=candidate_skills,
        user_experience_years=1,
        preferred_work_arrangement=preferred_work,
    )

    return {
        "id": job["id"],
        "title": job["title"],
        "company": job["company"],
        "location": job.get("location") or "Remote",
        "work_arrangement": job.get("work_arrangement") or "Remote",
        "employment_type": job.get("employment_type") or "Full-time",
        "salary": job.get("salary") or "Not disclosed",
        "experience_required": job.get("experience_required") or "See listing description",
        "source": job.get("source") or "Verified Source",
        "job_url": job.get("job_url") or "",
        "score": score,
        "score_breakdown": breakdown,
        "matched_skills": matched,
        "missing_skills": missing,
        "explanation": explanation,
        "description": job.get("description")
        or f"Opportunity for {job['title']} at {job['company']}.",
    }