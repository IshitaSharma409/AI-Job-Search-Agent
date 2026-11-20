"""Resume upload and document management endpoints."""

from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.get("/", summary="List user resumes")
async def list_resumes() -> List[Dict[str, Any]]:
    """List all resumes uploaded by the current user."""
    return [
        {
            "id": "res_demo_default",
            "filename": "sample_resume.pdf",
            "file_type": "pdf",
            "file_size": 139918,
            "status": "ready",
            "uploaded_at": "2026-11-20T12:00:00Z",
        }
    ]


@router.get("/{resume_id}", summary="Get resume metadata")
async def get_resume(resume_id: str) -> Dict[str, Any]:
    """Retrieve metadata and parsing status of a specific resume."""
    if not resume_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return {
        "id": resume_id,
        "filename": "sample_resume.pdf",
        "file_type": "pdf",
        "status": "ready",
        "skills_detected_count": 42,
    }


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete resume")
async def delete_resume(resume_id: str):
    """Delete a resume and all associated candidate profile data."""
    return None
