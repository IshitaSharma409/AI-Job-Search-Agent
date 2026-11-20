"""Small public job feeds used by the resume-based search app."""

import html
import os
import re
import tomllib
from pathlib import Path
from typing import Any

import requests


HIMALAYAS_URL = "https://himalayas.app/jobs/api/search"
THE_MUSE_URL = "https://www.themuse.com/api/public/jobs"
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
REQUEST_TIMEOUT = 20


def _plain_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value or ""))).strip()


def _muse_api_key() -> str:
    key = os.getenv("THEMUSE_API_KEY", "")
    secrets_path = Path.home() / ".streamlit" / "secrets.toml"
    if key or not secrets_path.exists():
        return key
    try:
        with secrets_path.open("rb") as secrets_file:
            return str(tomllib.load(secrets_file).get("themuse", {}).get("api_key", ""))
    except (OSError, tomllib.TOMLDecodeError):
        return ""


def _normalize_himalayas(job: dict[str, Any]) -> dict[str, Any]:
    job["sourceName"] = "Himalayas"
    job["workMode"] = "Remote"
    return job


def _normalize_muse(job: dict[str, Any]) -> dict[str, Any]:
    locations = job.get("locations") or []
    location_names = [
        str(item.get("name", "")) if isinstance(item, dict) else str(item)
        for item in locations
    ]
    company = job.get("company") or {}
    refs = job.get("refs") or {}
    description = job.get("contents", "") or ""
    location_text = ", ".join(name for name in location_names if name)
    work_mode = "Remote" if re.search(r"remote|flexible", location_text, re.I) else "See listing"
    return {
        "guid": f"themuse:{job.get('id') or refs.get('landing_page') or job.get('name')}",
        "title": job.get("name", "Untitled job"),
        "companyName": company.get("name", "Not listed"),
        "location": location_text or "See listing for location",
        "locationRestrictions": [],
        "workMode": work_mode,
        "excerpt": _plain_text(description)[:500],
        "description": description,
        "applicationLink": refs.get("landing_page", ""),
        "sourceName": "The Muse",
    }


def _normalize_arbeitnow(job: dict[str, Any]) -> dict[str, Any]:
    location = str(job.get("location", "") or "See listing for location")
    is_remote = bool(job.get("remote")) or bool(re.search(r"remote|worldwide", location, re.I))
    return {
        "guid": f"arbeitnow:{job.get('slug') or job.get('url') or job.get('title')}",
        "title": job.get("title", "Untitled job"),
        "companyName": job.get("company_name", "Not listed"),
        "location": location,
        "locationRestrictions": [],
        "workMode": "Remote" if is_remote else "See listing",
        "excerpt": _plain_text(job.get("description", ""))[:500],
        "description": job.get("description", ""),
        "applicationLink": job.get("url", ""),
        "sourceName": "Arbeitnow",
    }


def fetch_job_listings(search_terms: list[str], muse_global_pages: int = 2) -> tuple[list[dict[str, Any]], list[str]]:
    """Fetch a limited worldwide sample from free public feeds."""
    jobs: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    # Himalayas is a remote-only feed. Search India-specific and global results.
    queries = list(dict.fromkeys(term.strip() for term in search_terms if term.strip()))[:5]
    if queries:
        for index, term in enumerate(queries):
            param_sets = [{"q": term, "sort": "recent"}]
            if index == 0:
                param_sets.insert(0, {
                    "q": term,
                    "country": "IN",
                    "exclude_worldwide": "true",
                    "sort": "recent",
                })
            for params in param_sets:
                try:
                    response = requests.get(HIMALAYAS_URL, params=params, timeout=REQUEST_TIMEOUT)
                    response.raise_for_status()
                    for raw_job in response.json().get("jobs", []):
                        job = _normalize_himalayas(raw_job)
                        job_id = str(job.get("guid") or job.get("applicationLink") or "")
                        if job_id:
                            jobs[job_id] = job
                except (requests.RequestException, ValueError) as error:
                    errors.append(f"Himalayas search for '{term}' failed: {error}")

    # The Muse has location-based listings (including India) and supports pages.
    # Its API asks developers to register an app for use beyond testing.
    muse_key = _muse_api_key()
    if not muse_key:
        errors.append("The Muse feed is paused until you register an app and add its API key to your secrets.")
    else:
        muse_requests = [("India", 0)] + [(None, page) for page in range(muse_global_pages)]
        for location, page in muse_requests:
            params: dict[str, Any] = {"page": page, "api_key": muse_key}
            if location:
                params["location"] = location
            try:
                response = requests.get(THE_MUSE_URL, params=params, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                for raw_job in response.json().get("results", []):
                    job = _normalize_muse(raw_job)
                    job_id = str(job.get("guid") or "")
                    if job_id:
                        jobs[job_id] = job
            except (requests.RequestException, ValueError) as error:
                errors.append(f"The Muse ({location or 'worldwide'}) failed: {error}")

    # Arbeitnow is an extra public feed with Europe-heavy listings and varied work modes.
    for page in (1, 2):
        try:
            response = requests.get(ARBEITNOW_URL, params={"page": page}, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            for raw_job in response.json().get("data", []):
                job = _normalize_arbeitnow(raw_job)
                job_id = str(job.get("guid") or "")
                if job_id:
                    jobs[job_id] = job
        except (requests.RequestException, ValueError) as error:
            errors.append(f"Arbeitnow page {page} failed: {error}")

    return list(jobs.values()), errors
