"""Resume file extraction and candidate profiling service.

Extracts candidate name, contact, professional summary, canonical skills,
education, work experience, projects, and grounded target job titles from PDF and DOCX documents.
"""

import os
import re
from io import BytesIO
from typing import Dict, Any, List, Optional
from docx import Document

from backend.app.services.skill_extractor import extract_skills_from_text, clean_text, SKILL_ALIASES

_ROLE_NOUN_PATTERN = re.compile(
    r"\b(?:engineer|developer|analyst|scientist|intern|architect|specialist|"
    r"consultant|manager|lead|researcher|designer|administrator|programmer|"
    r"associate|coordinator|executive|technician)\b",
    re.IGNORECASE,
)

_KNOWN_ROLE_PHRASES = [
    "Machine Learning Engineer",
    "Deep Learning Engineer",
    "AI Engineer",
    "Artificial Intelligence Engineer",
    "Data Scientist",
    "Data Analyst",
    "Business Analyst",
    "Data Engineer",
    "NLP Engineer",
    "Computer Vision Engineer",
    "Python Backend Developer",
    "Python Developer",
    "Backend Developer",
    "Backend Engineer",
    "Frontend Developer",
    "Frontend Engineer",
    "Full Stack Developer",
    "Full Stack Engineer",
    "Software Engineer",
    "Software Developer",
    "DevOps Engineer",
    "Cloud Engineer",
    "MLOps Engineer",
    "Research Intern",
    "Data Science Intern",
    "Data Intern",
]

_PLACEHOLDER_TITLES = {
    "",
    "technical experience",
    "not detected",
    "candidate",
    "untitled",
    "recent",
    "organization / lab",
}


def is_valid_job_title(candidate: Optional[str], skills: Optional[List[str]] = None) -> bool:
    """Return True only when candidate looks like an actual job title, not a bare skill or placeholder."""
    if not candidate or not isinstance(candidate, str):
        return False
    cleaned = re.sub(r"\(.*?\)", "", candidate).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned or cleaned.lower() in _PLACEHOLDER_TITLES:
        return False
    if len(cleaned) < 3 or len(cleaned) > 70:
        return False

    skill_names = {s.lower() for s in SKILL_ALIASES.keys()}
    for alias_list in SKILL_ALIASES.values():
        skill_names.update(a.strip().lower() for a in alias_list)
    if skills:
        skill_names.update(s.strip().lower() for s in skills if s)

    if cleaned.lower() in skill_names and not _ROLE_NOUN_PATTERN.search(cleaned):
        return False

    return bool(_ROLE_NOUN_PATTERN.search(cleaned))


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using PyMuPDF (or pypdf fallback)."""
    text = ""
    try:
        import pymupdf  # PyMuPDF
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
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
        "education", "projects", "target role", "desired role",
    )

    for line in lines[:8]:
        cleaned = line.strip()
        if not cleaned:
            continue
        if cleaned.isdigit() or re.match(r"^page\s*\d+", cleaned, re.IGNORECASE):
            continue

        lower_line = cleaned.lower()
        if any(lower_line.startswith(p) for p in ignore_prefixes):
            continue

        if "@" in cleaned or "http" in lower_line or "|" in cleaned or "+91" in cleaned or "www." in lower_line:
            continue

        words = cleaned.split()
        if 1 <= len(words) <= 4 and re.match(r"^[A-Za-z\s\.\-']+$", cleaned):
            if 3 <= len(cleaned) <= 45:
                return cleaned.title()

    return None


def _extract_contact_info(text: str) -> Dict[str, Optional[str]]:
    """Extract candidate email, phone number, and location."""
    email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
    email = email_match.group(0) if email_match else None

    phone_match = re.search(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3,5}[-.\s]?\d{3,5}", text)
    phone = phone_match.group(0).strip() if phone_match else None

    location = None
    loc_match = re.search(
        r"(?:Shimla|Delhi|Bengaluru|Bangalore|Mumbai|Pune|Hyderabad|Noida|Gurgaon|Gurugram|Chennai|Kolkata|India|Remote)[^|\n,]*",
        text,
        re.IGNORECASE,
    )
    if loc_match:
        location = loc_match.group(0).strip()

    return {"email": email, "phone": phone, "location": location}


def _extract_section_raw(text: str, section_headers: List[str]) -> Optional[str]:
    """Extract raw multiline text belonging to a specific section heading."""
    headers_regex = "|".join(re.escape(h) for h in section_headers)
    pattern = rf"(?:^|\n)\s*(?:{headers_regex})\s*[:\-\n]\s*(.*?)(?=\n\s*[A-Z][A-Z\s&/]{{3,}}\s*[:\-\n]|\Z)"
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def _extract_section_block(text: str, section_headers: List[str]) -> Optional[str]:
    """Extract whitespace-normalized text belonging to a specific section heading."""
    raw = _extract_section_raw(text, section_headers)
    if raw:
        return re.sub(r"\s+", " ", raw).strip()
    return None


def _extract_education(text: str) -> List[Dict[str, Any]]:
    """Extract education degree, institution, and graduation year."""
    edu_block = _extract_section_block(text, ["EDUCATION", "ACADEMIC BACKGROUND", "QUALIFICATIONS"])
    if not edu_block:
        return []

    all_years = re.findall(r"\b(20[0-2][0-9]|199[0-9])\b", edu_block)
    grad_year = int(all_years[-1]) if all_years else None

    inst_match = re.search(
        r"([A-Za-z\s]+(?:College|University|Institute|School|Academy)[A-Za-z\s]*)",
        edu_block,
        re.IGNORECASE,
    )
    institution = inst_match.group(0).strip() if inst_match else "University Program"

    degree_match = re.search(
        r"(Bachelor[^\n,•|]*|Master[^\n,•|]*|B\.Tech[^\n,•|]*|B\.Sc[^\n,•|]*|M\.Sc[^\n,•|]*|M\.Tech[^\n,•|]*|Diploma[^\n,•|]*)",
        edu_block,
        re.IGNORECASE,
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


def _clean_extracted_title(raw_line: str) -> Optional[str]:
    """Extract a clean role title from a single experience header line."""
    line = re.sub(r"^[•\-\*\s]+", "", raw_line).strip()
    if not line:
        return None
    # Strip trailing date ranges on the same line
    line = re.sub(
        r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*\d{4}\s*[–\-to\s]+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*(?:\d{4}|Present)\b.*$",
        "",
        line,
        flags=re.IGNORECASE,
    ).strip()
    # Take the role segment before '|' or ' at ' or ' @ '
    head = re.split(r"\s*\|\s*|\s+@\s+|\s+at\s+|\s+[–—]\s+", line, maxsplit=1)[0].strip()
    if is_valid_job_title(head):
        return head
    match = re.search(
        r"\b([A-Za-z][A-Za-z0-9+/#&\s]{0,45}?(?:Engineer|Developer|Analyst|Scientist|Intern|Architect|Specialist|Consultant|Manager|Lead|Researcher|Designer))\b",
        head,
        re.IGNORECASE,
    )
    if match:
        candidate = match.group(1).strip()
        if is_valid_job_title(candidate):
            return candidate
    return None


def _extract_experience(text: str) -> List[Dict[str, Any]]:
    """Extract work history, internships, and job highlights while preserving line structure."""
    exp_raw = _extract_section_raw(text, ["EXPERIENCE", "WORK EXPERIENCE", "INTERNSHIP", "EMPLOYMENT HISTORY"])
    if not exp_raw:
        return []

    lines = [re.sub(r"\s+", " ", l).strip() for l in exp_raw.splitlines() if l.strip()]
    entries: List[Dict[str, Any]] = []
    duration_re = re.compile(
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*\d{4}\s*[–\-to\s]+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*(?:\d{4}|Present))",
        re.IGNORECASE,
    )

    for idx, line in enumerate(lines):
        # Skip pure bullet lines when hunting for role headers
        if line.startswith(("•", "-", "*")):
            continue
        title = _clean_extracted_title(line)
        if not title:
            continue

        company = "Organization / Lab"
        if "|" in line:
            parts = [p.strip() for p in line.split("|") if p.strip()]
            if len(parts) >= 2:
                comp_cand = duration_re.sub("", parts[1]).strip(" -–|,")
                if comp_cand:
                    company = comp_cand

        dur_match = duration_re.search(line)
        if not dur_match and idx + 1 < len(lines):
            dur_match = duration_re.search(lines[idx + 1])
        duration = dur_match.group(0).strip() if dur_match else "Recent"

        highlights = []
        for follow in lines[idx + 1: idx + 4]:
            if follow.startswith(("•", "-", "*")) or (not _clean_extracted_title(follow) and len(follow) > 25):
                highlights.append(follow.lstrip("•-* ").strip())

        entries.append({
            "title": title,
            "company": company,
            "duration": duration,
            "highlights": highlights or [re.sub(r"\s+", " ", exp_raw)[:300]],
        })

    if entries:
        return entries

    # Fallback only if an explicit role title exists in the section (never synthesize a fake title)
    flat_block = re.sub(r"\s+", " ", exp_raw).strip()
    dur_match = duration_re.search(flat_block)
    return [{
        "title": "",
        "company": "Organization / Lab",
        "duration": dur_match.group(0).strip() if dur_match else "Recent",
        "highlights": [flat_block[:300]],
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


def _extract_desired_roles(
    raw_text: str,
    experience: List[Dict[str, Any]],
    summary: Optional[str],
    skills: List[str],
) -> List[str]:
    """Extract grounded target job titles explicitly present in the resume.

    Never converts bare skills into job titles and never invents unrelated defaults.
    """
    roles: List[str] = []

    def _add_role(candidate: Optional[str]):
        if not candidate:
            return
        cleaned = re.sub(r"\(.*?\)", "", candidate).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        if is_valid_job_title(cleaned, skills):
            if not any(r.lower() == cleaned.lower() for r in roles):
                roles.append(cleaned)

    # 1. Explicit target/desired role lines in resume header/text
    for line in raw_text.splitlines()[:20]:
        m = re.match(r"^(?:target\s*role|desired\s*role|role|position|title)\s*[:\-]\s*(.+)$", line.strip(), re.IGNORECASE)
        if m:
            for part in re.split(r"[,/|;]+", m.group(1)):
                _add_role(part.strip())

    # 2. Explicit role titles from Experience entries
    for exp in experience:
        _add_role(exp.get("title"))

    # 3. Known multi-word role phrases explicitly mentioned in summary or top headline
    search_space = f"{raw_text[:600]}\n{summary or ''}"
    for phrase in _KNOWN_ROLE_PHRASES:
        if re.search(rf"\b{re.escape(phrase)}\b", search_space, re.IGNORECASE):
            _add_role(phrase)

    return roles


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

    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]

    candidate_name = _detect_candidate_name(lines)
    contact = _extract_contact_info(raw_text)

    summary = _extract_section_block(raw_text, ["PROFESSIONAL SUMMARY", "SUMMARY", "ABOUT ME", "OBJECTIVE", "PROFILE"])
    if not summary:
        for line in lines[2:8]:
            if len(line) > 60 and "@" not in line and "|" not in line:
                summary = line
                break
    if not summary:
        summary = "Candidate profile extracted from resume."

    detected_skills = extract_skills_from_text(raw_text)
    skills_block = _extract_section_block(raw_text, ["TECHNICAL SKILLS", "SKILLS", "KEY SKILLS", "CORE COMPETENCIES"])
    if skills_block:
        tokens = re.split(r"[•,|/\n]+", skills_block)
        for t in tokens:
            cleaned_token = t.strip()
            if 2 <= len(cleaned_token) <= 25 and not cleaned_token.isdigit():
                for canonical, aliases in SKILL_ALIASES.items():
                    if any(a.lower() == cleaned_token.lower() for a in aliases):
                        if canonical not in detected_skills:
                            detected_skills.append(canonical)

    education = _extract_education(raw_text)
    experience = _extract_experience(raw_text)
    projects = _extract_projects(raw_text)
    desired_roles = _extract_desired_roles(raw_text, experience, summary, detected_skills)

    is_low_text = len(raw_text) < 50 or (candidate_name is None and len(detected_skills) == 0)
    if is_low_text:
        candidate_name = None
        summary = "No readable text detected in this document. Scanned image or low-text PDF."
        desired_roles = []

    return {
        "full_name": candidate_name or "Not detected",
        "email": contact.get("email"),
        "phone": contact.get("phone"),
        "location": contact.get("location"),
        "summary": summary,
        "skills": detected_skills,
        "skills_count": len(detected_skills),
        "desired_roles": desired_roles,
        "education": education,
        "experience": experience,
        "projects": projects,
        "raw_text": raw_text,
        "file_size": len(file_bytes),
        "filename": filename,
        "is_low_text": is_low_text,
    }
