"""Application tracker and pipeline status endpoints."""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/applications", tags=["Applications"])


class ApplicationCreate(BaseModel):
    job_id: str = Field(description="Referenced job ID")
    job_title: str
    company: str
    status: str = Field(default="saved", description="saved, applied, interviewing, offered, rejected")
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    interview_date: Optional[str] = None


# Initial in-memory application pipeline sample for development
_SAMPLE_APPLICATIONS = [
    {
        "id": "app_01",
        "job_id": "job_demo_1",
        "job_title": "Machine Learning Engineer",
        "company": "DeepTech Innovations",
        "status": "applied",
        "applied_at": "2026-11-19T10:00:00Z",
        "notes": "Applied via Himalayas direct application link with customized resume.",
        "updated_at": "2026-11-19T10:00:00Z",
    },
    {
        "id": "app_02",
        "job_id": "job_demo_2",
        "job_title": "Python Backend Developer (FastAPI)",
        "company": "CloudScale Systems",
        "status": "interviewing",
        "applied_at": "2026-11-17T14:30:00Z",
        "notes": "Technical screening completed. System design round next week.",
        "updated_at": "2026-11-20T09:00:00Z",
    }
]


@router.get("/", summary="List all tracked applications")
async def list_applications(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve job applications in candidate pipeline, optionally filtered by status."""
    if status_filter:
        return [app for app in _SAMPLE_APPLICATIONS if app["status"].lower() == status_filter.lower()]
    return _SAMPLE_APPLICATIONS


@router.post("/", status_code=status.HTTP_201_CREATED, summary="Track a new job application")
async def create_application(payload: ApplicationCreate) -> Dict[str, Any]:
    """Add a job to the candidate application tracking pipeline."""
    new_app = {
        "id": f"app_{len(_SAMPLE_APPLICATIONS) + 1:02d}",
        "job_id": payload.job_id,
        "job_title": payload.job_title,
        "company": payload.company,
        "status": payload.status,
        "applied_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "notes": payload.notes or "",
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    _SAMPLE_APPLICATIONS.append(new_app)
    return new_app


@router.patch("/{application_id}", summary="Update application status or notes")
async def update_application(application_id: str, payload: ApplicationUpdate) -> Dict[str, Any]:
    """Update pipeline stage (e.g. from 'applied' to 'interviewing') and add notes."""
    for app in _SAMPLE_APPLICATIONS:
        if app["id"] == application_id:
            if payload.status:
                app["status"] = payload.status
            if payload.notes is not None:
                app["notes"] = payload.notes
            app["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            return app
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an application")
async def delete_application(application_id: str):
    """Remove a job application from tracking."""
    global _SAMPLE_APPLICATIONS
    _SAMPLE_APPLICATIONS = [app for app in _SAMPLE_APPLICATIONS if app["id"] != application_id]
    return None
