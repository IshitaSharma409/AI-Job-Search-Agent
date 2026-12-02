"""Platform-specific external job search URL construction and term derivation.

Builds compliant, pre-filled search URLs for LinkedIn, Naukri, Indeed, and Glassdoor
based on the selected candidate resume profile (roles, skills, location) and user edits.
Never fabricates unrelated job titles or turns skills into titles.
"""

import re
from typing import Dict, Any, List, Optional
from urllib.parse import quote_plus

from backend.app.services.resume_parser import is_valid_job_title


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


def clean_role_title(raw_title: Optional[str], skills: Optional[List[str]] = None) -> str:
    """Clean role title from experience/desired_roles; return '' if invalid or bare skill."""
    if not raw_title or not isinstance(raw_title, str):
        return ""
    title = re.sub(r"\(.*?\)", "", raw_title).strip()
    title = re.sub(r"\s+", " ", title).strip()
    if not title:
        return ""
    if not is_valid_job_title(title, skills):
        return ""
    return title


def _derive_location(profile: Optional[Dict[str, Any]], override_location: Optional[str]) -> str:
    if override_location is not None:
        return override_location.strip()
    if not profile:
        return ""
    if profile.get("location"):
        raw_loc = str(profile["location"]).strip()
        if "remote" in raw_loc.lower():
            return "Remote"
        first_part = raw_loc.split(",")[0].strip()
        if "india" in raw_loc.lower():
            return first_part if len(first_part) > 2 else "India"
        return first_part
    pref_locs = profile.get("preferred_locations") or (profile.get("preferences") or {}).get("preferred_locations") or []
    if pref_locs:
        return str(pref_locs[0]).strip()
    work_arr = profile.get("work_arrangement") or (profile.get("preferences") or {}).get("work_arrangement") or ""
    if str(work_arr).strip().lower() == "remote":
        return "Remote"
    return ""


def _build_keywords_from_role_and_skills(role: str, skills: List[str]) -> str:
    parts: List[str] = []
    seen_lower = set()
    if role.strip():
        parts.append(role.strip())
        seen_lower.update(w.lower() for w in role.strip().split())
    for sk in skills:
        clean_sk = str(sk or "").strip()
        if not clean_sk:
            continue
        if clean_sk.lower() in role.lower():
            continue
        if clean_sk.lower() not in seen_lower:
            parts.append(clean_sk)
            seen_lower.add(clean_sk.lower())
    return " ".join(parts).strip()


def derive_search_terms(
    profile: Optional[Dict[str, Any]],
    override_role: Optional[str] = None,
    override_skills: Optional[List[str]] = None,
    override_location: Optional[str] = None,
    override_keywords: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract search role, skills, keywords, and location from selected candidate profile or overrides.

    Never fabricates an unrelated job title when the resume has no clear target role,
    and never converts a skill name into a job title.
    """
    has_resume = bool(
        profile and (
            profile.get("has_profile")
            or profile.get("full_name")
            or profile.get("skills")
            or profile.get("experience")
            or profile.get("desired_roles")
        )
    )

    if not profile or not has_resume:
        role = override_role.strip() if override_role else ""
        skills = [s.strip() for s in override_skills if str(s).strip()] if override_skills else []
        location = override_location.strip() if override_location is not None else ""
        keywords = (
            override_keywords.strip()
            if override_keywords is not None
            else _build_keywords_from_role_and_skills(role, skills)
        )
        has_valid = bool(role or keywords)
        validation_message = None if has_valid else (
            "No resume selected or target role/keywords provided. Upload a resume or enter a job title or keywords to search."
        )
        return {
            "has_resume": False,
            "has_valid_search_terms": has_valid,
            "can_launch": has_valid,
            "validation_message": validation_message,
            "candidate_name": None,
            "resume_id": None,
            "role": role,
            "skills": skills,
            "location": location,
            "keywords": keywords,
        }

    profile_skills = [str(s).strip() for s in (profile.get("skills") or []) if str(s).strip()]

    # 1. Determine role (explicit user override -> desired_roles -> experience[].title; never turn skills into titles)
    role = ""
    if override_role is not None:
        role = override_role.strip()
    else:
        for desired in (profile.get("desired_roles") or []):
            cleaned = clean_role_title(desired, profile_skills)
            if cleaned:
                role = cleaned
                break
        if not role:
            for exp in (profile.get("experience") or []):
                cleaned = clean_role_title(exp.get("title"), profile_skills)
                if cleaned:
                    role = cleaned
                    break

    # 2. Determine skills
    if override_skills is not None:
        skills = [str(s).strip() for s in override_skills if str(s).strip()]
    else:
        skills = profile_skills[:4]

    # 3. Determine location
    location = _derive_location(profile, override_location)

    # 4. Determine keywords
    if override_keywords is not None:
        keywords = override_keywords.strip()
    else:
        keywords = _build_keywords_from_role_and_skills(role, skills[:3] if override_skills is None else skills)

    has_valid = bool(role or keywords)
    validation_message = None
    if not has_valid:
        validation_message = (
            "No clear target job title or search keywords were found in the selected resume. "
            "Please enter a job title or keywords before searching."
        )
    elif not role and keywords:
        validation_message = (
            "No explicit job title was found in this resume; using extracted skills as keywords. "
            "You can add a target job title before launching."
        )

    return {
        "has_resume": True,
        "has_valid_search_terms": has_valid,
        "can_launch": has_valid,
        "validation_message": validation_message,
        "candidate_name": profile.get("full_name"),
        "resume_id": profile.get("resume_id"),
        "role": role,
        "skills": skills,
        "location": location,
        "keywords": keywords,
    }


def build_platform_search_url(platform_id: str, keywords: str, location: str = "") -> str:
    """Build a standards-compliant, URL-encoded job search link for the specified platform.

    Returns '' when keywords are empty to prevent launching a broken search URL.
    """
    clean_keywords = (keywords or "").strip()
    if not clean_keywords:
        return ""

    clean_location = (location or "").strip()
    clean_platform = (platform_id or "").lower().strip()
    enc_k = quote_plus(clean_keywords)
    enc_l = quote_plus(clean_location)

    if clean_platform == "linkedin":
        if clean_location:
            return f"https://www.linkedin.com/jobs/search/?keywords={enc_k}&location={enc_l}"
        return f"https://www.linkedin.com/jobs/search/?keywords={enc_k}"

    if clean_platform == "naukri":
        if clean_location:
            return f"https://www.naukri.com/search?k={enc_k}&l={enc_l}"
        return f"https://www.naukri.com/search?k={enc_k}"

    if clean_platform == "indeed":
        loc_lower = clean_location.lower()
        is_india = any(
            city in loc_lower
            for city in ("india", "bengaluru", "bangalore", "delhi", "mumbai", "shimla", "hyderabad", "pune", "chennai", "noida", "gurgaon")
        )
        base = "https://in.indeed.com/jobs" if is_india else "https://www.indeed.com/jobs"
        if clean_location:
            return f"{base}?q={enc_k}&l={enc_l}"
        return f"{base}?q={enc_k}"

    if clean_platform == "glassdoor":
        if clean_location:
            return f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={enc_k}&locKeyword={enc_l}"
        return f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={enc_k}"

    return f"https://www.google.com/search?q={quote_plus((clean_keywords + ' ' + clean_location + ' jobs').strip())}"


def generate_all_external_search_links(
    profile: Optional[Dict[str, Any]],
    override_role: Optional[str] = None,
    override_skills: Optional[List[str]] = None,
    override_location: Optional[str] = None,
    override_keywords: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate search parameters and search URLs for all supported platforms."""
    terms = derive_search_terms(
        profile=profile,
        override_role=override_role,
        override_skills=override_skills,
        override_location=override_location,
        override_keywords=override_keywords,
    )

    keywords = terms["keywords"] or terms["role"]
    location = terms["location"]

    platforms_meta = {}
    for pid, meta in SUPPORTED_PLATFORMS.items():
        url = build_platform_search_url(pid, keywords, location) if terms["can_launch"] else ""
        platforms_meta[pid] = {
            "id": pid,
            "name": meta["name"],
            "badge_color": meta["badge_color"],
            "url": url,
            "can_launch": bool(url),
            "explanation": (
                f"You will search and apply directly on {meta['name']}. "
                "External platform results are not fetched or scored inside this app."
            ),
            "description": meta["description"],
        }

    return {
        **terms,
        "platforms": platforms_meta,
    }
