"""Test suite for External Platform Job Search Tabs and URL Construction.

Verifies:
1. Platform search URL formats for LinkedIn, Naukri, Indeed, Glassdoor.
2. Correct URL encoding of search terms and location.
3. Derivation from selected resume profile (roles, skills, location).
4. Safe behavior with missing resume or missing location.
5. Verification with fictional Viru Sharma resume.
"""

from urllib.parse import parse_qs, urlparse
import pytest

from backend.app.services.external_job_links import (
    build_platform_search_url,
    derive_search_terms,
    generate_all_external_search_links,
    SUPPORTED_PLATFORMS,
)


def test_supported_platforms_catalog():
    """Verify all four required platforms are configured."""
    assert "linkedin" in SUPPORTED_PLATFORMS
    assert "naukri" in SUPPORTED_PLATFORMS
    assert "indeed" in SUPPORTED_PLATFORMS
    assert "glassdoor" in SUPPORTED_PLATFORMS

    for pid in ["linkedin", "naukri", "indeed", "glassdoor"]:
        meta = SUPPORTED_PLATFORMS[pid]
        assert "name" in meta
        assert "base_url" in meta
        assert "description" in meta


def test_platform_search_url_construction():
    """Verify URL construction and query parameter formatting for each platform."""
    keywords = "Data Analyst Python SQL"
    location = "Remote"

    # 1. LinkedIn
    url_li = build_platform_search_url("linkedin", keywords, location)
    assert url_li.startswith("https://www.linkedin.com/jobs/search/?")
    assert "keywords=Data+Analyst+Python+SQL" in url_li or "keywords=Data%20Analyst%20Python%20SQL" in url_li
    assert "location=Remote" in url_li

    # 2. Naukri
    url_nk = build_platform_search_url("naukri", keywords, location)
    assert url_nk.startswith("https://www.naukri.com/search?")
    assert "k=Data+Analyst+Python+SQL" in url_nk or "k=Data%20Analyst%20Python%20SQL" in url_nk
    assert "l=Remote" in url_nk

    # 3. Indeed
    url_ind = build_platform_search_url("indeed", keywords, location)
    assert "indeed.com/jobs?" in url_ind
    assert "q=Data+Analyst+Python+SQL" in url_ind or "q=Data%20Analyst%20Python%20SQL" in url_ind
    assert "l=Remote" in url_ind

    # Indeed India specific routing
    url_ind_in = build_platform_search_url("indeed", keywords, "Bengaluru, India")
    assert url_ind_in.startswith("https://in.indeed.com/jobs?")

    # 4. Glassdoor
    url_gd = build_platform_search_url("glassdoor", keywords, location)
    assert url_gd.startswith("https://www.glassdoor.com/Job/jobs.htm?")
    assert "sc.keyword=Data+Analyst+Python+SQL" in url_gd or "sc.keyword=Data%20Analyst%20Python%20SQL" in url_gd
    assert "locKeyword=Remote" in url_gd


def test_url_encoding_special_characters():
    """Verify special characters (spaces, slashes, ampersands, plus) are properly URL encoded."""
    keywords = "C++ Developer / Machine Learning & AI"
    location = "Bengaluru / Remote, India"

    url_li = build_platform_search_url("linkedin", keywords, location)
    parsed = urlparse(url_li)
    qs = parse_qs(parsed.query)

    assert "keywords" in qs
    assert qs["keywords"][0] == keywords
    assert "location" in qs
    assert qs["location"][0] == location
    # Verify no raw unencoded spaces or ampersands in raw URL
    assert " " not in url_li


def test_derive_search_terms_with_viru_sharma_profile():
    """Verify terms derived from Viru Sharma's profile match extracted details."""
    viru_profile = {
        "full_name": "Viru Sharma",
        "resume_id": "res_viru_test",
        "location": "Shimla, Himachal Pradesh, India",
        "desired_roles": ["Data Analyst", "AI Engineer"],
        "skills": ["Python", "SQL", "Excel", "Pandas", "NumPy", "Power BI", "Statistics"],
        "experience": [
            {
                "title": "Data Analyst Intern (Fictional)",
                "company": "Demo Analytics Lab",
                "duration": "Jan 2025 – Jun 2025",
            }
        ],
    }

    terms = derive_search_terms(viru_profile)

    assert terms["has_resume"] is True
    assert terms["candidate_name"] == "Viru Sharma"
    assert "Data Analyst" in terms["role"]
    assert "Python" in terms["skills"]
    assert "SQL" in terms["skills"]
    assert "Excel" in terms["skills"]
    assert len(terms["skills"]) <= 4
    assert terms["location"] in ("Shimla", "India", "Remote")
    assert "Data Analyst" in terms["keywords"]
    assert "Python" in terms["keywords"]

    # Generate full payload
    full = generate_all_external_search_links(viru_profile)
    assert full["has_resume"] is True
    assert len(full["platforms"]) == 4

    # Verify each platform URL contains Viru's keywords
    for pid in ["linkedin", "naukri", "indeed", "glassdoor"]:
        p = full["platforms"][pid]
        assert "url" in p
        assert "Data+Analyst" in p["url"] or "Data%20Analyst" in p["url"]
        assert "Python" in p["url"]


def test_missing_resume_behavior():
    """Verify safe behavior when no resume is uploaded or selected (never fabricates a title)."""
    terms_empty = derive_search_terms(None)
    assert terms_empty["has_resume"] is False
    assert terms_empty["candidate_name"] is None
    assert terms_empty["role"] == ""
    assert terms_empty["keywords"] == ""
    assert terms_empty["has_valid_search_terms"] is False
    assert terms_empty["can_launch"] is False
    assert terms_empty["validation_message"]

    full_empty = generate_all_external_search_links(None)
    assert full_empty["has_resume"] is False
    assert full_empty["can_launch"] is False
    assert len(full_empty["platforms"]) == 4
    for pid in ["linkedin", "naukri", "indeed", "glassdoor"]:
        assert full_empty["platforms"][pid]["url"] == ""
        assert full_empty["platforms"][pid]["can_launch"] is False


def test_missing_location_and_skills_not_titles():
    """Verify missing location, empty-keyword guard, and that skills never become job titles."""
    profile_skills_only = {
        "full_name": "Skill Only Candidate",
        "desired_roles": ["Python", "SQL", "Docker"],
        "skills": ["Python", "SQL", "Docker"],
        "location": None,
        "preferred_locations": [],
        "experience": [],
    }

    terms = derive_search_terms(profile_skills_only)
    assert terms["role"] == "", "Bare skills must never be converted into a job title"
    assert "Python" in terms["keywords"]
    assert terms["location"] == ""
    assert terms["validation_message"] is not None

    # Empty keywords must not produce a broken external URL
    assert build_platform_search_url("linkedin", "", "Remote") == ""

    url = build_platform_search_url("linkedin", "Backend Developer Python", "")
    assert "keywords=" in url
    assert "location=" not in url


def test_user_custom_overrides():
    """Verify user can override role, keywords, and location without changing the stored resume."""
    profile = {
        "full_name": "Viru Sharma",
        "skills": ["Python", "SQL", "Excel"],
        "location": "Shimla",
        "experience": [{"title": "Data Analyst"}],
    }

    terms = derive_search_terms(
        profile=profile,
        override_role="Senior AI Engineer",
        override_location="Hyderabad",
        override_keywords="Senior AI Engineer FastAPI PyTorch",
    )

    assert terms["role"] == "Senior AI Engineer"
    assert terms["location"] == "Hyderabad"
    assert terms["keywords"] == "Senior AI Engineer FastAPI PyTorch"
    assert terms["can_launch"] is True
