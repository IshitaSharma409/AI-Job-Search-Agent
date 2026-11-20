"""Application tracker and pipeline status endpoints.

Maintains real candidate application and interview history. Starts at zero
and only records applications and interviews when explicitly added by the candidate.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/applications", tags=["Applications"])


class ApplicationCreate(BaseModel):
    job_id: str = Field(description="Referenced job ID or hash")
    job_title: str
    company: str
    status: str = Field(default="saved", description="saved, applied, interviewing, offered, rejected")
    notes: Optional[str] = None
    interview_date: Optional[str] = None
    interview_round: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    interview_date: Optional[str] = None
    interview_round: Optional[str] = None


# Persistent in-memory storage for active session - starts at ZERO applications and ZERO interviews
_APPLICATIONS: List[Dict[str, Any]] = []


@router.get("/", summary="List all tracked applications")
async def list_applications(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve job applications in candidate pipeline, optionally filtered by status."""
    if status_filter:
        return [app for app in _APPLICATIONS if app.get("status", "").lower() == status_filter.lower()]
    return list(_APPLICATIONS)


@router.get("/stats", summary="Get application and interview metrics")
async def get_application_stats() -> Dict[str, int]:
    """Return counts of jobs saved, applied to, and interviews attended."""
    counts = {
        "total": len(_APPLICATIONS),
        "saved": 0,
        "applied": 0,
        "interviewing": 0,
        "offered": 0,
        "rejected": 0,
    }
    for app in _APPLICATIONS:
        st = app.get("status", "saved").lower()
        if st in counts:
            counts[st] += 1
        else:
            counts["saved"] += 1
    return counts


@router.post("/", status_code=status.HTTP_201_CREATED, summary="Track a new job application")
async def create_application(payload: ApplicationCreate) -> Dict[str, Any]:
    """Add a real job to the candidate application pipeline only upon explicit user action."""
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    new_app = {
        "id": f"app_{len(_APPLICATIONS) + 1:03d}_{int(datetime.now().timestamp())}",
        "job_id": payload.job_id,
        "job_title": payload.job_title,
        "company": payload.company,
        "status": payload.status.lower(),
        "applied_at": now_iso,
        "notes": payload.notes or "",
        "interview_date": payload.interview_date,
        "interview_round": payload.interview_round,
        "updated_at": now_iso,
    }
    _APPLICATIONS.append(new_app)
    return new_app


@router.patch("/{application_id}", summary="Update application status or record interview")
async def update_application(application_id: str, payload: ApplicationUpdate) -> Dict[str, Any]:
    """Update pipeline stage and record explicit interview notes or dates."""
    for app in _APPLICATIONS:
        if app["id"] == application_id:
            if payload.status:
                app["status"] = payload.status.lower()
            if payload.notes is not None:
                app["notes"] = payload.notes
            if payload.interview_date is not None:
                app["interview_date"] = payload.interview_date
            if payload.interview_round is not None:
                app["interview_round"] = payload.interview_round
            app["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            return app
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an application")
async def delete_application(application_id: str):
    """Remove a job application from tracking."""
    global _APPLICATIONS
    _APPLICATIONS = [app for app in _APPLICATIONS if app["id"] != application_id]
    return None
