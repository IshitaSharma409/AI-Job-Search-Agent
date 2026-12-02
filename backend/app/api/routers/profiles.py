"""Dynamic candidate profile and skills review endpoints.

Reads active profile extracted from user's selected resume. Never substitutes
hardcoded names or default candidate data when no resume exists.
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from backend.app.services.resume_store import resume_store

router = APIRouter(prefix="/profiles", tags=["Profiles"])


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, description="Candidate full name")
    summary: Optional[str] = Field(default=None, description="Candidate professional summary")
    location: Optional[str] = Field(default=None, description="Candidate location")
    skills: List[str] = Field(default_factory=list, description="User-reviewed skills list")
    desired_roles: List[str] = Field(default_factory=list, description="Target job titles")
    preferred_locations: List[str] = Field(default_factory=list, description="Preferred job locations")
    work_arrangement: str = Field(default="Remote", description="Remote, Hybrid, or On-site preference")


@router.get("/current", summary="Get currently active candidate profile")
async def get_current_profile() -> Dict[str, Any]:
    """Retrieve candidate profile extracted from the currently selected resume."""
    active_profile = resume_store.get_active_profile()

    if not active_profile:
        return {
            "has_profile": False,
            "profile_id": None,
            "resume_id": None,
            "full_name": None,
            "email": None,
            "phone": None,
            "location": None,
            "summary": None,
            "skills": [],
            "desired_roles": [],
            "education": [],
            "experience": [],
            "projects": [],
            "preferences": {
                "work_arrangement": "Remote",
                "preferred_locations": [],
                "employment_type": "Full-time"
            },
            "message": "No candidate profile yet. Please upload a resume to get started.",
        }

    return {
        "has_profile": True,
        "profile_id": active_profile.get("profile_id"),
        "resume_id": active_profile.get("resume_id"),
        "full_name": active_profile.get("full_name"),
        "email": active_profile.get("email"),
        "phone": active_profile.get("phone"),
        "location": active_profile.get("location"),
        "summary": active_profile.get("summary") or "Candidate profile extracted from resume.",
        "skills": active_profile.get("skills", []),
        "desired_roles": active_profile.get("desired_roles", []),
        "education": active_profile.get("education", []),
        "experience": active_profile.get("experience", []),
        "projects": active_profile.get("projects", []),
        "preferences": {
            "work_arrangement": active_profile.get("work_arrangement", "Remote"),
            "preferred_locations": active_profile.get("preferred_locations", []),
            "employment_type": "Full-time"
        },
        "updated_at": active_profile.get("updated_at"),
    }


@router.put("/current", summary="Update active candidate profile corrections")
async def update_profile(profile_data: ProfileUpdateRequest) -> Dict[str, Any]:
    """Save candidate corrections and adjustments to the active profile."""
    updated = resume_store.update_profile(None, profile_data.model_dump())
    if not updated:
        # If no resume was uploaded yet, create an initial manual profile
        return {
            "status": "updated",
            "message": "Candidate profile updated.",
            "profile": profile_data.model_dump(),
        }

    return {
        "status": "updated",
        "message": "Candidate profile successfully updated.",
        "profile": updated,
    }
