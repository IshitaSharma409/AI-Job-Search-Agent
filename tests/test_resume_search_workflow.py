"""Comprehensive automated test suite for Resume-Based Job Search and Dynamic Candidate Profile.

Tests:
1. Dynamic Candidate Name & Profile (no hardcoded Ishita Sharma).
2. Fictional Viru Sharma DOCX parsing (Name, Skills, Education, Experience).
3. Low-text PDF parsing (never outputs '1' as name or summary, detects low text).
4. 'Find Jobs for This Resume' 5-factor scoring using resume's skills.
5. Multiple resume handling and active resume switching.
"""

from pathlib import Path
import pytest

from backend.app.services.resume_parser import parse_resume_bytes
from backend.app.services.resume_store import ResumeStore
from backend.app.services.job_matcher import calculate_match_breakdown

VIRU_DOCX = Path("private_uploads/5ad42663a4434cd294bbeeab677968af.docx")
LOW_TEXT_PDF = Path("private_uploads/5f1ea10fbc1a4398ab56a5039670f666.pdf")


def test_viru_sharma_extraction():
    """Verify Viru Sharma DOCX extraction: Name, Contact, Skills, Education, Experience."""
    assert VIRU_DOCX.exists(), f"Missing {VIRU_DOCX}"
    with open(VIRU_DOCX, "rb") as f:
        viru_bytes = f.read()

    viru_parsed = parse_resume_bytes(viru_bytes, "Viru_Sharma_Resume.docx")

    # Name validation
    assert viru_parsed["full_name"] == "Viru Sharma", f"Expected Viru Sharma, got {viru_parsed['full_name']}"
    assert "Ishita" not in str(viru_parsed)
    assert viru_parsed["full_name"] != "1"

    # Contact details
    assert viru_parsed["email"] == "viru.test@example.com"
    assert "Shimla" in (viru_parsed["location"] or "")

    # Skills taxonomy
    skills = [s.lower() for s in viru_parsed["skills"]]
    assert "python" in skills
    assert "sql" in skills
    assert "excel" in skills
    assert any(s in skills for s in ["pandas", "power bi", "statistics", "data cleaning"])
    assert viru_parsed["skills_count"] >= 5

    # Education
    assert len(viru_parsed["education"]) >= 1
    edu = viru_parsed["education"][0]
    assert "Bachelor" in edu["degree"] or "Computer" in edu["degree"]
    assert "Himachal" in edu["institution"] or "College" in edu["institution"]
    assert edu["year"] == 2024

    # Experience
    assert len(viru_parsed["experience"]) >= 1
    exp = viru_parsed["experience"][0]
    assert "Analyst" in exp["title"] or "Intern" in exp["title"]


def test_low_text_pdf_handling():
    """Verify that image-only or low-text PDF never extracts '1' as name or summary."""
    assert LOW_TEXT_PDF.exists(), f"Missing {LOW_TEXT_PDF}"
    with open(LOW_TEXT_PDF, "rb") as f:
        low_text_bytes = f.read()

    low_text_parsed = parse_resume_bytes(low_text_bytes, "scanned_resume.pdf")

    assert low_text_parsed["full_name"] != "1", "Must not extract '1' as name"
    assert low_text_parsed["full_name"] in ("Not detected", None)
    assert low_text_parsed["summary"] != "1", "Must not extract '1' as summary"
    assert low_text_parsed["is_low_text"] is True


def test_multi_resume_store_and_isolation(tmp_path):
    """Verify separate resume profiles, active switching, and no mixing of candidate data."""
    store = ResumeStore(index_path=tmp_path / "resumes_test_index.json")

    # Resume 1: Viru Sharma
    with open(VIRU_DOCX, "rb") as f:
        viru_parsed = parse_resume_bytes(f.read(), "Viru_Sharma.docx")
    rec1 = store.add_resume(viru_parsed, "storage_viru.docx")
    assert store.active_resume_id == rec1["id"]

    prof1 = store.get_active_profile()
    assert prof1["full_name"] == "Viru Sharma"
    assert "Python" in prof1["skills"]

    # Resume 2: Alex Doe (Go/Rust Developer)
    alex_parsed = {
        "filename": "Alex_Doe_CV.pdf",
        "full_name": "Alex Doe",
        "email": "alex.doe@example.com",
        "summary": "Cloud Engineer specializing in Go, Rust, and Kubernetes.",
        "skills": ["Go", "Rust", "Kubernetes", "Docker", "PostgreSQL"],
        "skills_count": 5,
        "education": [{"degree": "B.S. Computer Science", "institution": "NYU", "year": 2022}],
        "experience": [{"title": "Cloud Engineer", "company": "Tech Corp", "duration": "2022-Present"}],
        "projects": [],
        "file_size": 2048,
    }
    rec2 = store.add_resume(alex_parsed, "storage_alex.pdf")
    assert store.active_resume_id == rec2["id"]

    prof2 = store.get_active_profile()
    assert prof2["full_name"] == "Alex Doe"
    assert "Go" in prof2["skills"]
    assert "Python" not in prof2["skills"]

    # Switch back to Viru Sharma
    assert store.set_active_resume(rec1["id"]) is True
    prof_switched = store.get_active_profile()
    assert prof_switched["full_name"] == "Viru Sharma"
    assert "Python" in prof_switched["skills"]
    assert "Go" not in prof_switched["skills"], "Skills must NOT mix between resumes!"

    # Listing resumes
    resumes = store.list_resumes()
    assert len(resumes) == 2
    assert resumes[0]["is_active"] is True
    assert resumes[1]["is_active"] is False


def test_grounded_5_factor_matching_for_resume():
    """Verify 5-factor scoring calculates fit grounded in the resume's canonical skills."""
    with open(VIRU_DOCX, "rb") as f:
        viru_parsed = parse_resume_bytes(f.read(), "Viru_Sharma.docx")

    data_analyst_job = {
        "id": "job_da_1",
        "title": "Junior Data Analyst",
        "company": "Analytics Insights Co.",
        "description": "Looking for a Data Analyst proficient in Python, SQL, and Excel for data cleaning.",
        "skills": ["Python", "SQL", "Excel", "Data Cleaning"],
        "work_arrangement": "Remote",
    }

    score, breakdown, matched, missing, explanation = calculate_match_breakdown(
        job=data_analyst_job,
        candidate_skills=viru_parsed["skills"],
        user_experience_years=1,
        preferred_work_arrangement="Remote",
    )

    assert score >= 85, f"Expected >= 85% match for Viru on Data Analyst role, got {score}%"
    assert breakdown["skills_score"] == 100
    assert "Python" in matched
    assert "SQL" in matched
    assert len(missing) == 0
    assert "Scores:" in explanation
