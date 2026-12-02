"""Resume upload, multi-resume management, and profile extraction endpoints."""

import os
import uuid
from pathlib import Path
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, UploadFile, File, status

from backend.app.core.config import settings
from backend.app.services.resume_parser import parse_resume_bytes
from backend.app.services.resume_store import resume_store

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", status_code=status.HTTP_201_CREATED, summary="Upload, parse, and save candidate resume")
async def upload_resume(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Upload a resume (.pdf or .docx), validate, extract text and parse candidate profile."""
    filename = file.filename or "uploaded_resume.pdf"
    ext = os.path.splitext(filename)[1].lower()
    
    if ext not in (".pdf", ".docx", ".doc"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "INVALID_FILE_TYPE", "message": f"Unsupported file type '{ext}'. Only .pdf and .docx are permitted."},
        )

    file_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "FILE_TOO_LARGE", "message": f"File exceeds maximum size limit of {settings.MAX_UPLOAD_SIZE_MB}MB."},
        )

    # Secure local storage
    upload_dir = Path(settings.UPLOAD_DIRECTORY)
    upload_dir.mkdir(parents=True, exist_ok=True)
    storage_filename = f"{uuid.uuid4().hex}{ext}"
    storage_path = upload_dir / storage_filename

    with open(storage_path, "wb") as f:
        f.write(file_bytes)

    # Extract text and candidate profile
    try:
        parsed = parse_resume_bytes(file_bytes, filename)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error_code": "PARSE_ERROR", "message": str(exc)},
        )

    # Save to persistent multi-resume store
    record = resume_store.add_resume(parsed, storage_filename)

    return {
        "resume_id": record["id"],
        "profile_id": record["profile_id"],
        "filename": filename,
        "file_size": len(file_bytes),
        "status": "parsed",
        "full_name": parsed["full_name"],
        "email": parsed.get("email"),
        "phone": parsed.get("phone"),
        "location": parsed.get("location"),
        "summary": parsed["summary"],
        "skills_detected": parsed["skills"],
        "skills_count": len(parsed["skills"]),
        "desired_roles": parsed.get("desired_roles", []),
        "education": parsed.get("education", []),
        "experience": parsed.get("experience", []),
        "projects": parsed.get("projects", []),
        "is_low_text": parsed.get("is_low_text", False),
        "message": "Resume uploaded, parsed, and candidate profile activated successfully.",
    }


@router.get("/", summary="List all uploaded resumes")
async def list_resumes() -> List[Dict[str, Any]]:
    """List all resumes uploaded by user with their candidate names and active status."""
    return resume_store.list_resumes()


@router.get("/active", summary="Get currently active resume and profile")
async def get_active_resume() -> Dict[str, Any]:
    """Retrieve the currently selected active resume and profile."""
    active = resume_store.get_active_resume()
    if not active:
        return {"has_active": False, "resume": None, "message": "No active resume selected."}
    return {"has_active": True, "resume": active}


@router.post("/{resume_id}/select", summary="Select active resume for job search")
async def select_active_resume(resume_id: str) -> Dict[str, Any]:
    """Switch active resume context for matching and dashboard."""
    success = resume_store.set_active_resume(resume_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    active_profile = resume_store.get_active_profile()
    return {
        "status": "success",
        "active_resume_id": resume_id,
        "active_profile": active_profile,
        "message": f"Switched active candidate profile to {active_profile.get('full_name') or 'Selected Candidate'}.",
    }


@router.get("/{resume_id}", summary="Get resume metadata and profile")
async def get_resume(resume_id: str) -> Dict[str, Any]:
    """Retrieve metadata and candidate profile of a specific resume."""
    resume = resume_store.get_resume(resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return resume


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete resume")
async def delete_resume(resume_id: str):
    """Delete a resume and its associated candidate profile."""
    success = resume_store.delete_resume(resume_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return None
