"""Resume file extraction and candidate profiling service."""

import os
import re
from io import BytesIO
from typing import Dict, Any, List
from docx import Document

from backend.app.services.skill_extractor import extract_skills_from_text, clean_text


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using PyMuPDF (or pypdf fallback)."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        if text.strip():
            return text
    except Exception:
        pass

    # Fallback to pypdf
    try:
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:
        raise ValueError(f"Failed to read PDF document: {exc}")


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from Microsoft Word (.docx) document."""
    try:
        doc = Document(BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            paragraphs.extend(cell.text for row in table.rows for cell in row.cells)
        return "\n".join(paragraphs)
    except Exception as exc:
        raise ValueError(f"Failed to read DOCX document: {exc}")


def parse_resume_bytes(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Parse resume binary into raw text and structured candidate profile."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_bytes)
    elif ext in (".docx", ".doc"):
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: '{ext}'. Allowed: .pdf, .docx")

    raw_text = clean_text(raw_text)
    if not raw_text.strip():
        raise ValueError("No readable text found in document. Ensure file is not an image-only scan.")

    # Extract technical skills
    detected_skills = extract_skills_from_text(raw_text)

    # Detect candidate name from first lines
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    full_name = lines[0] if lines and len(lines[0]) < 50 else "Candidate"

    # Extract summary snippet
    summary = raw_text[:350] + ("..." if len(raw_text) > 350 else "")

    return {
        "full_name": full_name,
        "summary": summary,
        "raw_text": raw_text,
        "skills": detected_skills,
        "file_size": len(file_bytes),
        "filename": filename,
    }
