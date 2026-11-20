"""Source Registry and Platform Transparency Catalog.

Defines all supported job platforms, their legal access requirements,
compliance models, and current connection status.
"""

from typing import Dict, Any, List


# Complete catalog of prioritized platforms and authorized feeds
PLATFORM_CATALOG: Dict[str, Dict[str, Any]] = {
    "linkedin": {
        "id": "linkedin",
        "name": "LinkedIn Jobs",
        "category": "Enterprise Professional Network",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "LinkedIn Talent Solutions Partner API",
        "compliance_note": "Scraping prohibited by LinkedIn User Agreement §8.2 and protected by Cloudflare. Integration requires official Enterprise Client ID & Secret.",
        "env_keys": ["LINKEDIN_CLIENT_ID", "LINKEDIN_CLIENT_SECRET"],
    },
    "naukri": {
        "id": "naukri",
        "name": "Naukri.com",
        "category": "Indian Tech & Professional Portal",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Naukri Resdex Enterprise API",
        "compliance_note": "Automated scraping blocked by Akamai Bot Manager and restricted under Info Edge Terms. Integration requires Naukri Enterprise Recruiter API credentials.",
        "env_keys": ["NAUKRI_API_KEY"],
    },
    "indeed": {
        "id": "indeed",
        "name": "Indeed",
        "category": "Global Aggregator",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Indeed Publisher / Sponsored Jobs API",
        "compliance_note": "Direct scraping prohibited by Indeed Terms of Service. Integration requires official Indeed Publisher / Partner API Key.",
        "env_keys": ["INDEED_PUBLISHER_ID", "INDEED_API_KEY"],
    },
    "glassdoor": {
        "id": "glassdoor",
        "name": "Glassdoor",
        "category": "Employer Reviews & Careers",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Glassdoor Partner API",
        "compliance_note": "Requires Glassdoor API partnership credentials. Direct scraping is restricted under Glassdoor Terms of Use.",
        "env_keys": ["GLASSDOOR_PARTNER_ID", "GLASSDOOR_KEY"],
    },
    "foundit": {
        "id": "foundit",
        "name": "Foundit (Monster India)",
        "category": "Indian Job Portal",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Foundit Recruiter Partner API",
        "compliance_note": "Requires enterprise partner API credentials for automated job feed access.",
        "env_keys": ["FOUNDIT_API_KEY"],
    },
    "internshala": {
        "id": "internshala",
        "name": "Internshala",
        "category": "Internships & Early Career",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Employer Portal Integration",
        "compliance_note": "Requires authenticated employer API integration. Open public API is not provided.",
        "env_keys": ["INTERNSHALA_API_TOKEN"],
    },
    "wellfound": {
        "id": "wellfound",
        "name": "Wellfound (AngelList)",
        "category": "Startup & Venture Roles",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Wellfound Talent API",
        "compliance_note": "Requires official Wellfound Recruiter / Talent API credentials.",
        "env_keys": ["WELLFOUND_API_KEY"],
    },
    "cutshort": {
        "id": "cutshort",
        "name": "Cutshort",
        "category": "AI-Verified Tech Hiring",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Cutshort Recruiter Webhook API",
        "compliance_note": "Operates an invite-only recruiter network; requires webhook authorization.",
        "env_keys": ["CUTSHORT_API_KEY"],
    },
    "hirist": {
        "id": "hirist",
        "name": "Hirist",
        "category": "Premium Tech Careers",
        "status": "requires_api_key",
        "is_connected": False,
        "access_method": "Hirist Enterprise Recruiter Feed",
        "compliance_note": "Requires Hirist enterprise recruiter API agreement.",
        "env_keys": ["HIRIST_API_KEY"],
    },
    "company_careers": {
        "id": "company_careers",
        "name": "Company Career Pages (Greenhouse & Lever ATS)",
        "category": "Direct Employer ATS Boards",
        "status": "connected",
        "is_connected": True,
        "access_method": "Official Public Company ATS APIs (Greenhouse, Lever)",
        "compliance_note": "Permitted public job board feeds directly from hiring companies (e.g. Canonical, Cloudflare, Automattic, GitLab).",
        "env_keys": [],
    },
    "himalayas": {
        "id": "himalayas",
        "name": "Himalayas Jobs",
        "category": "Remote Engineering Feed",
        "status": "connected",
        "is_connected": True,
        "access_method": "Official Public REST API (https://himalayas.app/jobs/api)",
        "compliance_note": "Permitted public developer endpoint returning verified remote vacancies.",
        "env_keys": [],
    },
    "remotive": {
        "id": "remotive",
        "name": "Remotive",
        "category": "Global Remote Tech Jobs",
        "status": "connected",
        "is_connected": True,
        "access_method": "Official Public REST API (https://remotive.com/api/remote-jobs)",
        "compliance_note": "Official open public API for developer and engineering roles.",
        "env_keys": [],
    },
    "themuse": {
        "id": "themuse",
        "name": "The Muse",
        "category": "Verified Employer Openings",
        "status": "connected",
        "is_connected": True,
        "access_method": "Official Public REST API (https://www.themuse.com/api/public/jobs)",
        "compliance_note": "Official public API from participating enterprise employers.",
        "env_keys": ["THEMUSE_API_KEY"],
    },
    "jobicy": {
        "id": "jobicy",
        "name": "Jobicy",
        "category": "Worldwide Remote Jobs",
        "status": "connected",
        "is_connected": True,
        "access_method": "Official Public REST API (https://jobicy.com/api/v2/remote-jobs)",
        "compliance_note": "Official public syndication API for verified remote vacancies.",
        "env_keys": [],
    },
    "arbeitnow": {
        "id": "arbeitnow",
        "name": "Arbeitnow",
        "category": "Global & EU Tech Jobs",
        "status": "connected",
        "is_connected": True,
        "access_method": "Official Public REST API (https://www.arbeitnow.com/api/job-board-api)",
        "compliance_note": "Official public job API featuring visa sponsorship and remote roles.",
        "env_keys": [],
    },
    "local_vault": {
        "id": "local_vault",
        "name": "Local Verified Database (job_agent.db)",
        "category": "Internal Verified Storage",
        "status": "connected",
        "is_connected": True,
        "access_method": "SQLite Read-Only URI Query",
        "compliance_note": "218 previously verified, authentic job opportunities stored locally.",
        "env_keys": [],
    },
}


def list_source_platforms() -> List[Dict[str, Any]]:
    """Return all platform metadata for UI filtering and transparency disclosure."""
    return list(PLATFORM_CATALOG.values())


def get_connected_sources() -> List[str]:
    """Return list of source IDs that are currently connected and queryable."""
    return [s_id for s_id, s_info in PLATFORM_CATALOG.items() if s_info.get("is_connected")]
