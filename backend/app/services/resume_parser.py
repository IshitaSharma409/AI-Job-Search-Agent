"""Resume file extraction and candidate profiling service.

Extracts candidate name, contact, professional summary, canonical skills,
education, work experience, and projects from PDF and DOCX documents.
"""

import os
import re
import html
from io import BytesIO
from typing import Dict, Any, List, Optional
from docx import Document

from backend.app.services.skill_extractor import extract_skills_from_text, clean_text, SKILL_ALIASES


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using PyMuPDF (or pypdf fallback)."""
    text = ""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        if len(text.strip()) > 30:
            return text
    except Exception:
        pass

    # Fallback to pypdf
    try:
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(file_bytes))
        pypdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        if len(pypdf_text.strip()) > len(text.strip()):
            return pypdf_text
    except Exception:
        pass

    return text


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from Microsoft Word (.docx) document preserving paragraph structure."""
    try:
        doc = Document(BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cell_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cell_texts:
                    paragraphs.append(" | ".join(cell_texts))
        return "\n".join(paragraphs)
    except Exception as exc:
        raise ValueError(f"Failed to read DOCX document: {exc}")


def _detect_candidate_name(lines: List[str]) -> Optional[str]:
    """Extract candidate name from header lines, safely ignoring numbers, headers, and contact metadata."""
    ignore_prefixes = (
        "resume", "curriculum vitae", "cv", "page", "fictional", 
        "not a real person", "profile", "summary", "contact", "phone",
        "email", "address", "about me", "objective", "experience", "skills",
        "education", "projects"
    )

    for line in lines[:8]:
        cleaned = line.strip()
        if not cleaned:
            continue
        # Skip pure digits, page numbers, or short symbols (e.g. "1", "1 of 2")
        if cleaned.isdigit() or re.match(r"^page\s*\d+", cleaned, re.IGNORECASE):
            continue
        
        lower_line = cleaned.lower()
        if any(lower_line.startswith(p) for p in ignore_prefixes):
            continue
        
        # Skip lines containing email, URL, or phone patterns
        if "@" in cleaned or "http" in lower_line or "|" in cleaned or "+91" in cleaned or "www." in lower_line:
            continue

        # Look for 1 to 4 word tokens consisting of letters and standard name punctuation
        words = cleaned.split()
        if 1 <= len(words) <= 4 and re.match(r"^[A-Za-z\s\.\-']+$", cleaned):
            if len(cleaned) >= 3 and len(cleaned) <= 45:
                # Return clean title case
                return cleaned.title()

    return None


def _extract_contact_info(text: str) -> Dict[str, Optional[str]]:
    """Extract candidate email, phone number, and location."""
    email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
    email = email_match.group(0) if email_match else None

    phone_match = re.search(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3,5}[-.\s]?\d{3,5}", text)
    phone = phone_match.group(0).strip() if phone_match else None

    # Location heuristic (e.g. City, State, Country)
    location = None
    loc_match = re.search(r"(?:Shimla|Delhi|Bengaluru|Bangalore|Mumbai|Pune|Hyderabad|Noida|Gurgaon|Gurugram|Chennai|Kolkata|India|Remote)[^|\n,]*", text, re.IGNORECASE)
    if loc_match:
        location = loc_match.group(0).strip()

    return {"email": email, "phone": phone, "location": location}


def _extract_section_block(text: str, section_headers: List[str]) -> Optional[str]:
    """Extract text belonging to a specific section heading."""
    headers_regex = "|".join(re.escape(h) for h in section_headers)
    pattern = rf"(?:^|\n)\s*(?:{headers_regex})\s*[:\-\n]\s*(.*?)(?=\n\s*[A-Z\s]{{4,}}\s*[:\-\n]|\Z)"
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    if match:
        block = match.group(1).strip()
        # Clean multi-space
        return re.sub(r"\s+", " ", block).strip()
    return None


def _extract_education(text: str) -> List[Dict[str, Any]]:
    """Extract education degree, institution, and graduation year."""
    edu_block = _extract_section_block(text, ["EDUCATION", "ACADEMIC BACKGROUND", "QUALIFICATIONS"])
    if not edu_block:
        return []

    # Detect graduation year (take latest year in education block, e.g. 2024 from 2021 – 2024)
    all_years = re.findall(r"\b(20[0-2][0-9]|199[0-9])\b", edu_block)
    grad_year = int(all_years[-1]) if all_years else None

    # Detect institution (College, University, Institute)
    inst_match = re.search(
        r"([A-Za-z\s]+(?:College|University|Institute|School|Academy)[A-Za-z\s]*)",
        edu_block,
        re.IGNORECASE
    )
    institution = inst_match.group(0).strip() if inst_match else "University Program"

    # Detect degree
    degree_match = re.search(
        r"(Bachelor[^\n,•|]*|Master[^\n,•|]*|B\.Tech[^\n,•|]*|B\.Sc[^\n,•|]*|M\.Sc[^\n,•|]*|M\.Tech[^\n,•|]*|Diploma[^\n,•|]*)",
        edu_block,
        re.IGNORECASE
    )
    degree = degree_match.group(0).strip() if degree_match else "Higher Education Degree"
    if inst_match and institution in degree:
        degree = degree.replace(institution, "").strip()

    return [{
        "degree": degree,
        "institution": institution,
        "year": grad_year,
        "details": edu_block[:250],
    }]


def _extract_experience(text: str) -> List[Dict[str, Any]]:
    """Extract work history, internships, and job highlights."""
    exp_block = _extract_section_block(text, ["EXPERIENCE", "WORK EXPERIENCE", "INTERNSHIP", "EMPLOYMENT HISTORY"])
    if not exp_block:
        return []

    # Search for role title
    role_match = re.search(
        r"([A-Za-z\s]+(?:Engineer|Developer|Analyst|Intern|Scientist|Specialist|Associate|Lead|Manager)[A-Za-z\s]*)",
        exp_block,
        re.IGNORECASE
    )
    role_title = role_match.group(0).strip() if role_match else "Technical Experience"

    # Search for dates (e.g. Jan 2025 – Jun 2025 or 2023 – 2024)
    duration_match = re.search(
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*\d{4}\s*[–\-to\s]+\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*(?:\d{4}|Present))",
        exp_block,
        re.IGNORECASE
    )
    duration = duration_match.group(0).strip() if duration_match else "Recent"

    return [{
        "title": role_title,
        "company": "Organization / Lab",
        "duration": duration,
        "highlights": [exp_block[:300]],
    }]


def _extract_projects(text: str) -> List[Dict[str, Any]]:
    """Extract projects from resume."""
    proj_block = _extract_section_block(text, ["PROJECTS", "ACADEMIC PROJECTS", "KEY PROJECTS"])
    if not proj_block:
        return []
    return [{
        "title": "Technical Project",
        "description": proj_block[:250],
    }]


def parse_resume_bytes(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Parse resume binary into structured candidate profile."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_bytes)
    elif ext in (".docx", ".doc"):
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: '{ext}'. Allowed: .pdf, .docx")

    raw_text = raw_text.strip()
    if not raw_text:
        raise ValueError("No readable text found in document. Ensure file is not an image-only scan.")

    # Split into clean lines for header analysis
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]

    # Candidate name detection
    candidate_name = _detect_candidate_name(lines)

    # Contact info
    contact = _extract_contact_info(raw_text)

    # Summary
    summary = _extract_section_block(raw_text, ["PROFESSIONAL SUMMARY", "SUMMARY", "ABOUT ME", "OBJECTIVE", "PROFILE"])
    if not summary:
        # Fallback to the first descriptive text after headers
        for line in lines[2:8]:
            if len(line) > 60 and "@" not in line and "|" not in line:
                summary = line
                break
    if not summary:
        summary = "Candidate profile extracted from resume."

    # Skills detection (canonical dictionary matching)
    detected_skills = extract_skills_from_text(raw_text)

    # Specific skills block extraction
    skills_block = _extract_section_block(raw_text, ["TECHNICAL SKILLS", "SKILLS", "KEY SKILLS", "CORE COMPETENCIES"])
    if skills_block:
        # Split by bullets or commas
        tokens = re.split(r"[•,|/\n]+", skills_block)
        for t in tokens:
            cleaned_token = t.strip()
            if 2 <= len(cleaned_token) <= 25 and not cleaned_token.isdigit():
                # Check canonical aliases
                for canonical, aliases in SKILL_ALIASES.items():
                    if any(a.lower() == cleaned_token.lower() for a in aliases):
                        if canonical not in detected_skills:
                            detected_skills.append(canonical)

    # Education, experience, projects
    education = _extract_education(raw_text)
    experience = _extract_experience(raw_text)
    projects = _extract_projects(raw_text)

    # Scanned image warning
    is_low_text = len(raw_text) < 50 or (candidate_name is None and len(detected_skills) == 0)
    if is_low_text:
        candidate_name = None
        summary = "No readable text detected in this document. Scanned image or low-text PDF."

    return {
        "full_name": candidate_name or "Not detected",
        "email": contact.get("email"),
        "phone": contact.get("phone"),
        "location": contact.get("location"),
        "summary": summary,
        "skills": detected_skills,
        "skills_count": len(detected_skills),
        "education": education,
        "experience": experience,
        "projects": projects,
        "raw_text": raw_text,
        "file_size": len(file_bytes),
        "filename": filename,
        "is_low_text": is_low_text,
    }
