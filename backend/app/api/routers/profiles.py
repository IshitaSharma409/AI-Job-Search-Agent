"""Candidate profile and skills review endpoints."""

from typing import Dict, Any, List
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/profiles", tags=["Profiles"])


class ProfileUpdateRequest(BaseModel):
    summary: str = Field(description="Candidate professional summary")
    skills: List[str] = Field(default_factory=list, description="User-reviewed skills list")
    desired_roles: List[str] = Field(default_factory=list, description="Target job titles")
    preferred_locations: List[str] = Field(default_factory=list, description="Preferred job locations")
    work_arrangement: str = Field(default="Any", description="Remote, Hybrid, or On-site preference")


@router.get("/current", summary="Get current candidate profile")
async def get_current_profile() -> Dict[str, Any]:
    """Retrieve the current active candidate profile extracted from the resume."""
    return {
        "profile_id": "prof_active_01",
        "full_name": "Ishita Sharma",
        "summary": "AI Engineer & Data Scientist specializing in Machine Learning, Python, and Agentic Workflows.",
        "skills": [
            "Python", "SQL", "Machine Learning", "FastAPI", "React",
            "LangGraph", "ChromaDB", "PyTorch", "Docker"
        ],
        "education": [
            {
                "degree": "B.Tech / M.Sc in Computer Science / Data Science",
                "institution": "University Program",
                "year": 2024
            }
        ],
        "experience": [
            {
                "title": "AI & Data Science Intern",
                "company": "Tech Labs",
                "duration": "2024",
                "highlights": ["Built recommendation pipelines", "Integrated LLM workflows"]
            }
        ],
        "preferences": {
            "work_arrangement": "Remote",
            "preferred_locations": ["India", "Remote worldwide"],
            "employment_type": "Full-time"
        }
    }


@router.put("/current", summary="Update candidate profile corrections")
async def update_profile(profile_data: ProfileUpdateRequest) -> Dict[str, Any]:
    """Save candidate corrections and adjustments to the extracted profile."""
    return {
        "status": "updated",
        "message": "Candidate profile successfully updated.",
        "profile": profile_data.model_dump(),
    }
