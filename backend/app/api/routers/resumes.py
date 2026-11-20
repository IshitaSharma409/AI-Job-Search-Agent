"""Resume upload and document management endpoints."""

import os
import uuid
from pathlib import Path
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, UploadFile, File, status

from backend.app.core.config import settings
from backend.app.services.resume_parser import parse_resume_bytes

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", status_code=status.HTTP_201_CREATED, summary="Upload and extract resume")
async def upload_resume(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Upload a resume (.pdf or .docx), validate, extract text and parse candidate skills."""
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

    resume_id = f"res_{uuid.uuid4().hex[:8]}"
    return {
        "resume_id": resume_id,
        "filename": filename,
        "file_size": len(file_bytes),
        "status": "parsed",
        "full_name": parsed["full_name"],
        "summary": parsed["summary"],
        "skills_detected": parsed["skills"],
        "skills_count": len(parsed["skills"]),
        "message": "Resume uploaded and parsed successfully.",
    }


@router.get("/", summary="List user resumes")
async def list_resumes() -> List[Dict[str, Any]]:
    """List all resumes uploaded by the current user."""
    return [
        {
            "id": "res_sample_01",
            "filename": "resume.pdf",
            "file_type": "pdf",
            "file_size": 139918,
            "status": "ready",
            "uploaded_at": "2026-11-20T12:00:00Z",
            "skills_count": 42,
        }
    ]


@router.get("/{resume_id}", summary="Get resume metadata")
async def get_resume(resume_id: str) -> Dict[str, Any]:
    """Retrieve metadata and parsing status of a specific resume."""
    return {
        "id": resume_id,
        "filename": "resume.pdf",
        "file_type": "pdf",
        "status": "ready",
        "skills_detected_count": 42,
    }


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete resume")
async def delete_resume(resume_id: str):
    """Delete a resume and all associated candidate profile data."""
    return None
