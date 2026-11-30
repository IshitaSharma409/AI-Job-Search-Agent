"""Platform-specific external job search URL construction and term derivation.

Builds compliant, pre-filled search URLs for LinkedIn, Naukri, Indeed, and Glassdoor
based on candidate resume profile (roles, skills, location).
"""

import re
from typing import Dict, Any, List, Optional
from urllib.parse import quote_plus


SUPPORTED_PLATFORMS = {
    "linkedin": {
        "id": "linkedin",
        "name": "LinkedIn",
        "badge_color": "blue",
        "base_url": "https://www.linkedin.com/jobs/search/",
        "description": "Professional network job search pre-filled with your resume skills and desired role.",
    },
    "naukri": {
        "id": "naukri",
        "name": "Naukri",
        "badge_color": "indigo",
        "base_url": "https://www.naukri.com/search",
        "description": "Leading Indian job portal search pre-filled with your canonical skills and location.",
    },
    "indeed": {
        "id": "indeed",
        "name": "Indeed",
        "badge_color": "sky",
        "base_url": "https://www.indeed.com/jobs",
        "description": "Global job search aggregator pre-filled with keywords and target location.",
    },
    "glassdoor": {
        "id": "glassdoor",
        "name": "Glassdoor",
        "badge_color": "emerald",
        "base_url": "https://www.glassdoor.com/Job/jobs.htm",
        "description": "Job and company review platform search pre-filled with target role and skills.",
    },
}


def clean_role_title(raw_title: Optional[str]) -> str:
    """Clean role title from experience/profile for search query."""
    if not raw_title or not raw_title.strip():
        return "Data Analyst"
    title = raw_title.strip()
    # Remove markers like (Fictional), (Contract), etc.
    title = re.sub(r"\(.*?\)", "", title).strip()
    # Remove extra spaces
    title = re.sub(r"\s+", " ", title).strip()
    return title or "Data Analyst"


def derive_search_terms(
    profile: Optional[Dict[str, Any]],
    override_role: Optional[str] = None,
    override_skills: Optional[List[str]] = None,
    override_location: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract search role, top skills, and location from candidate profile or overrides."""
    if not profile or not profile.get("full_name") and not profile.get("skills"):
        role = override_role or "Data Analyst"
        skills = override_skills if override_skills is not None else ["Python", "SQL", "Excel"]
        location = override_location or "Remote"
        keywords = f"{role} {' '.join(skills[:3])}".strip()
        return {
            "has_resume": False,
            "candidate_name": None,
            "resume_id": None,
            "role": role,
            "skills": skills[:4],
            "location": location,
            "keywords": keywords,
        }

    # 1. Determine role
    if override_role and override_role.strip():
        role = override_role.strip()
    elif profile.get("experience") and len(profile["experience"]) > 0:
        first_exp = profile["experience"][0]
        role = clean_role_title(first_exp.get("title"))
    elif profile.get("desired_roles") and len(profile["desired_roles"]) > 0:
        role = profile["desired_roles"][0]
    else:
        role = "Data Analyst"

    # 2. Determine skills
    if override_skills is not None:
        skills = [s.strip() for s in override_skills if s.strip()][:4]
    else:
        all_skills = profile.get("skills", [])
        # Prioritize technical canonical skills (take up to 3-4)
        skills = all_skills[:4] if all_skills else []

    # 3. Determine location
    if override_location and override_location.strip():
        location = override_location.strip()
    elif profile.get("location"):
        raw_loc = profile["location"]
        if "remote" in raw_loc.lower():
            location = "Remote"
        elif "india" in raw_loc.lower():
            # If candidate location contains India (e.g. 'Shimla, Himachal Pradesh, India')
            # use 'India' or the first city
            first_part = raw_loc.split(",")[0].strip()
            location = first_part if len(first_part) > 2 else "India"
        else:
            location = raw_loc.split(",")[0].strip()
    elif profile.get("preferred_locations"):
        location = profile["preferred_locations"][0]
    else:
        location = "Remote"

    # 4. Formulate query string
    skill_part = " ".join(skills[:3])
    keywords = f"{role} {skill_part}".strip()

    return {
        "has_resume": True,
        "candidate_name": profile.get("full_name"),
        "resume_id": profile.get("resume_id"),
        "role": role,
        "skills": skills,
        "location": location,
        "keywords": keywords,
    }


def build_platform_search_url(platform_id: str, keywords: str, location: str = "") -> str:
    """Build a standards-compliant, URL-encoded job search link for the specified platform."""
    clean_platform = platform_id.lower().strip()
    enc_k = quote_plus(keywords.strip())
    enc_l = quote_plus(location.strip())

    if clean_platform == "linkedin":
        # LinkedIn Jobs URL format
        if location.strip():
            return f"https://www.linkedin.com/jobs/search/?keywords={enc_k}&location={enc_l}"
        return f"https://www.linkedin.com/jobs/search/?keywords={enc_k}"

    elif clean_platform == "naukri":
        # Naukri Jobs search format
        loc_param = enc_l if location.strip() else "india"
        return f"https://www.naukri.com/search?k={enc_k}&l={loc_param}"

    elif clean_platform == "indeed":
        # Indeed Jobs format (in.indeed.com if location contains India or is India-focused)
        is_india = "india" in location.lower() or "bengaluru" in location.lower() or "delhi" in location.lower() or "mumbai" in location.lower() or "shimla" in location.lower()
        base = "https://in.indeed.com/jobs" if is_india else "https://www.indeed.com/jobs"
        if location.strip():
            return f"{base}?q={enc_k}&l={enc_l}"
        return f"{base}?q={enc_k}"

    elif clean_platform == "glassdoor":
        # Glassdoor search format
        if location.strip():
            return f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={enc_k}&locKeyword={enc_l}"
        return f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={enc_k}"

    else:
        # Fallback to general web search if unknown
        return f"https://www.google.com/search?q={quote_plus(keywords + ' ' + location + ' jobs')}"


def generate_all_external_search_links(
    profile: Optional[Dict[str, Any]],
    override_role: Optional[str] = None,
    override_skills: Optional[List[str]] = None,
    override_location: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate search parameters and search URLs for all supported platforms."""
    terms = derive_search_terms(
        profile=profile,
        override_role=override_role,
        override_skills=override_skills,
        override_location=override_location,
    )

    keywords = terms["keywords"]
    location = terms["location"]

    platforms_meta = {}
    for pid, meta in SUPPORTED_PLATFORMS.items():
        url = build_platform_search_url(pid, keywords, location)
        platforms_meta[pid] = {
            "id": pid,
            "name": meta["name"],
            "badge_color": meta["badge_color"],
            "url": url,
            "explanation": f"You will search and apply directly on {meta['name']}. This action opens the official job listings page in a new browser tab with pre-filled search parameters.",
            "description": meta["description"],
        }

    return {
        **terms,
        "platforms": platforms_meta,
    }
