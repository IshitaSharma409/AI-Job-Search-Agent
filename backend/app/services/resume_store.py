"""Persistent storage for multiple resumes and candidate profiles.

Ensures candidate profiles are tied to their respective resumes,
supports selecting active resumes, and prevents mixing candidate information.
"""

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger("backend.services.resume_store")

INDEX_FILE_PATH = Path("private_uploads/resumes_index.json")


def utcnow_str():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ResumeStore:
    """Manages separate candidate profiles and uploaded resumes."""

    def __init__(self, index_path: Optional[Path] = None):
        self.index_path = index_path or INDEX_FILE_PATH
        self.resumes: Dict[str, Dict[str, Any]] = {}
        self.active_resume_id: Optional[str] = None
        self._load()

    def _load(self):
        """Load resumes index from disk if present."""
        if self.index_path.exists():
            try:
                with open(self.index_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.resumes = data.get("resumes", {})
                    self.active_resume_id = data.get("active_resume_id")
            except Exception as exc:
                logger.warning(f"Could not load resumes index: {exc}")
                self.resumes = {}
                self.active_resume_id = None

    def _save(self):
        """Persist resumes index to disk."""
        try:
            self.index_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.index_path, "w", encoding="utf-8") as f:
                json.dump({
                    "resumes": self.resumes,
                    "active_resume_id": self.active_resume_id,
                }, f, indent=2, ensure_ascii=False)
        except Exception as exc:
            logger.warning(f"Could not save resumes index: {exc}")

    def add_resume(self, parsed_data: Dict[str, Any], storage_filename: str) -> Dict[str, Any]:
        """Save a new resume, create its candidate profile, and set it as active."""
        resume_id = f"res_{uuid.uuid4().hex[:8]}"
        profile_id = f"prof_{uuid.uuid4().hex[:8]}"
        now = utcnow_str()

        # Build candidate profile specifically for this resume
        candidate_name = parsed_data.get("full_name")
        if candidate_name in ("Not detected", "Candidate", "1"):
            candidate_name = None

        parsed_location = parsed_data.get("location")
        preferred_locations = [parsed_location] if parsed_location else []
        desired_roles = [r for r in (parsed_data.get("desired_roles") or []) if r]

        profile = {
            "profile_id": profile_id,
            "resume_id": resume_id,
            "full_name": candidate_name,
            "email": parsed_data.get("email"),
            "phone": parsed_data.get("phone"),
            "location": parsed_location,
            "summary": parsed_data.get("summary"),
            "skills": parsed_data.get("skills", []),
            "education": parsed_data.get("education", []),
            "experience": parsed_data.get("experience", []),
            "projects": parsed_data.get("projects", []),
            "desired_roles": desired_roles,
            "preferred_locations": preferred_locations,
            "work_arrangement": "Remote",
            "preferences": {
                "work_arrangement": "Remote",
                "preferred_locations": preferred_locations,
                "employment_type": "Full-time",
            },
            "updated_at": now,
        }

        resume_record = {
            "id": resume_id,
            "profile_id": profile_id,
            "filename": parsed_data.get("filename", "resume"),
            "storage_filename": storage_filename,
            "file_size": parsed_data.get("file_size", 0),
            "file_type": os.path.splitext(parsed_data.get("filename", ""))[1].replace(".", "").lower() or "pdf",
            "status": "ready",
            "uploaded_at": now,
            "candidate_name": candidate_name,
            "skills_count": len(parsed_data.get("skills", [])),
            "is_active": True,
            "profile": profile,
        }

        # Mark previous resumes as inactive
        for r in self.resumes.values():
            r["is_active"] = False

        self.resumes[resume_id] = resume_record
        self.active_resume_id = resume_id
        self._save()

        return resume_record

    def list_resumes(self) -> List[Dict[str, Any]]:
        """List all uploaded resumes with candidate name and active status."""
        return [
            {
                "id": r["id"],
                "profile_id": r["profile_id"],
                "filename": r["filename"],
                "file_type": r["file_type"],
                "file_size": r["file_size"],
                "status": r["status"],
                "uploaded_at": r["uploaded_at"],
                "candidate_name": r.get("candidate_name"),
                "skills_count": r.get("skills_count", 0),
                "is_active": r["id"] == self.active_resume_id,
            }
            for r in self.resumes.values()
        ]

    def get_resume(self, resume_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific resume and its profile."""
        return self.resumes.get(resume_id)

    def get_active_resume(self) -> Optional[Dict[str, Any]]:
        """Retrieve currently selected active resume."""
        if self.active_resume_id and self.active_resume_id in self.resumes:
            return self.resumes[self.active_resume_id]
        if self.resumes:
            first_id = next(iter(self.resumes))
            self.active_resume_id = first_id
            return self.resumes[first_id]
        return None

    def get_active_profile(self) -> Optional[Dict[str, Any]]:
        """Retrieve candidate profile for currently selected resume."""
        active_res = self.get_active_resume()
        if active_res and "profile" in active_res:
            return active_res["profile"]
        return None

    def set_active_resume(self, resume_id: str) -> bool:
        """Switch active resume to resume_id."""
        if resume_id in self.resumes:
            self.active_resume_id = resume_id
            for r_id, r in self.resumes.items():
                r["is_active"] = (r_id == resume_id)
            self._save()
            return True
        return False

    def update_profile(self, resume_id: Optional[str], update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update candidate profile corrections for a specific or active resume."""
        target_id = resume_id or self.active_resume_id
        if not target_id or target_id not in self.resumes:
            return None

        profile = self.resumes[target_id]["profile"]
        if "full_name" in update_data and update_data["full_name"]:
            profile["full_name"] = update_data["full_name"]
            self.resumes[target_id]["candidate_name"] = update_data["full_name"]
        if "summary" in update_data and update_data["summary"]:
            profile["summary"] = update_data["summary"]
        if "skills" in update_data and isinstance(update_data["skills"], list):
            profile["skills"] = update_data["skills"]
            self.resumes[target_id]["skills_count"] = len(update_data["skills"])
        if "desired_roles" in update_data:
            profile["desired_roles"] = update_data["desired_roles"]
        if "location" in update_data and update_data["location"] is not None:
            profile["location"] = update_data["location"]
        if "preferred_locations" in update_data:
            profile["preferred_locations"] = update_data["preferred_locations"]
            if "preferences" not in profile or not isinstance(profile["preferences"], dict):
                profile["preferences"] = {}
            profile["preferences"]["preferred_locations"] = update_data["preferred_locations"]
        if "work_arrangement" in update_data:
            profile["work_arrangement"] = update_data["work_arrangement"]
            if "preferences" not in profile or not isinstance(profile["preferences"], dict):
                profile["preferences"] = {}
            profile["preferences"]["work_arrangement"] = update_data["work_arrangement"]

        profile["updated_at"] = utcnow_str()
        self._save()
        return profile

    def delete_resume(self, resume_id: str) -> bool:
        """Delete resume and its associated profile."""
        if resume_id in self.resumes:
            del self.resumes[resume_id]
            if self.active_resume_id == resume_id:
                self.active_resume_id = next(iter(self.resumes)) if self.resumes else None
            self._save()
            return True
        return False


# Singleton instance for the application
resume_store = ResumeStore()
