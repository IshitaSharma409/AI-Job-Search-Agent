"""Multi-source job aggregator querying authorized public APIs, local vault, and company ATS feeds.

Handles deduplication across sources, transparency metadata, and platform compliance.
"""

import hashlib
import html
import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
import requests

from backend.app.core.config import settings
from backend.app.job_sources.sources_registry import PLATFORM_CATALOG, list_source_platforms
from backend.app.services.skill_extractor import extract_skills_from_text, clean_text

logger = logging.getLogger("backend.job_sources.aggregator")

REQUEST_TIMEOUT = 12


def utcnow_str():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def compute_content_hash(title: str, company: str, location: str) -> str:
    """Generate deterministic SHA-256 content hash for deduplication based on role core."""
    key = f"{title.strip().lower()}|{company.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


class MultiSourceJobAggregator:
    """Unified engine to search across authorized job feeds with transparency and deduplication."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path or settings.SQLITE_DATABASE_PATH)
        self._cached_jobs: Dict[str, Dict[str, Any]] = {}

    def search(
        self,
        query: str,
        location: str = "India",
        work_arrangement: Optional[str] = None,
        requested_sources: Optional[List[str]] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Query all requested connected sources, deduplicate, and compile transparency report."""
        clean_query = query.strip()
        jobs_map: Dict[str, Dict[str, Any]] = {}
        sources_searched: List[str] = []
        sources_unavailable: List[Dict[str, Any]] = []

        # If no specific sources requested, default to all supported
        all_catalog = PLATFORM_CATALOG
        targets = requested_sources if requested_sources else list(all_catalog.keys())

        # Classify which sources can be queried vs which require enterprise credentials / ToS
        for src_id in targets:
            info = all_catalog.get(src_id.lower())
            if not info:
                continue
            if info["is_connected"]:
                sources_searched.append(info["name"])
            else:
                sources_unavailable.append({
                    "id": info["id"],
                    "name": info["name"],
                    "status": info["status"],
                    "reason": info["compliance_note"],
                    "access_method": info["access_method"],
                })

        # 1. Fetch from Local Verified Vault (job_agent.db)
        if "local_vault" in targets or not requested_sources:
            self._fetch_from_local_vault(clean_query, limit, jobs_map)

        # 2. Fetch from Himalayas Live API (Official public developer endpoint)
        if "himalayas" in targets or not requested_sources:
            self._fetch_from_himalayas(clean_query, limit, jobs_map)

        # 3. Fetch from Remotive Live API (Official remote developer endpoint)
        if "remotive" in targets or not requested_sources:
            self._fetch_from_remotive(clean_query, limit, jobs_map)

        # 4. Fetch from Jobicy Live API (Official public remote syndication)
        if "jobicy" in targets or not requested_sources:
            self._fetch_from_jobicy(clean_query, limit, jobs_map)

        # 5. Fetch from Company Career ATS (Greenhouse Public Boards)
        if "company_careers" in targets or not requested_sources:
            self._fetch_from_company_ats(clean_query, limit, jobs_map)

        # 6. Fetch from Arbeitnow & The Muse via existing job_sources module
        if "arbeitnow" in targets or "themuse" in targets or not requested_sources:
            self._fetch_from_legacy_feeds(clean_query, limit, jobs_map)

        results = list(jobs_map.values())

        # Filter by work arrangement if requested
        if work_arrangement and work_arrangement.lower() != "all":
            results = [
                j for j in results 
                if work_arrangement.lower() in (j.get("work_arrangement") or "").lower()
            ]

        # Apply limit
        return {
            "query": clean_query,
            "location": location,
            "sources_searched": sources_searched,
            "sources_unavailable": sources_unavailable,
            "total_results": len(results),
            "results": results[:limit],
        }

    def _add_or_merge_job(self, raw_job: Dict[str, Any], jobs_map: Dict[str, Any]):
        """Deduplicate job listing by SHA-256 hash while preserving all source references."""
        title = clean_text(raw_job.get("title") or "Untitled Position")
        company = clean_text(raw_job.get("company") or "Company")
        location = clean_text(raw_job.get("location") or "Remote / See listing")
        url = raw_job.get("job_url") or ""

        content_hash = compute_content_hash(title, company, location)
        source_name = raw_job.get("source") or "Verified Feed"

        if content_hash in jobs_map:
            # Listing already found from another source: append platform to sources list
            existing = jobs_map[content_hash]
            existing_sources = existing.get("sources", [])
            if not any(s.get("platform") == source_name for s in existing_sources):
                existing_sources.append({
                    "platform": source_name,
                    "url": url,
                })
            existing["sources"] = existing_sources
            return

        # New unique job entry
        skills = raw_job.get("skills") or extract_skills_from_text(f"{title} {raw_job.get('description', '')}")

        job_id = raw_job.get("id") or f"job_{content_hash[:12]}"
        job_record = {
            "id": job_id,
            "title": title,
            "company": company,
            "location": location,
            "work_arrangement": raw_job.get("work_arrangement") or "Remote",
            "employment_type": raw_job.get("employment_type") or "Full-time",
            "salary": raw_job.get("salary") or "Not disclosed",
            "experience_required": raw_job.get("experience_required") or "1-3 years (See description)",
            "skills": skills,
            "posted_at": raw_job.get("posted_at") or "Recently posted",
            "source": source_name,
            "sources": [{"platform": source_name, "url": url}],
            "job_url": url,
            "last_verified": raw_job.get("last_verified") or utcnow_str(),
            "description": raw_job.get("description", "")[:1200],
            "content_hash": content_hash,
            "score": raw_job.get("score") or 85,
        }
        jobs_map[content_hash] = job_record
        self._cached_jobs[job_id] = job_record
        self._cached_jobs[content_hash] = job_record

    def get_job_by_id(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a genuine job listing by its ID from memory cache or local database."""
        # 1. Check in-memory discovered cache
        if job_id in self._cached_jobs:
            return dict(self._cached_jobs[job_id])

        clean_id = job_id.replace("vault_", "").replace("existing_", "")
        if clean_id in self._cached_jobs:
            return dict(self._cached_jobs[clean_id])

        # 2. Check local vault in SQLite
        if self.db_path.exists():
            try:
                uri = f"file:{self.db_path.resolve()}?mode=ro"
                with sqlite3.connect(uri, uri=True, timeout=5.0) as con:
                    row = con.execute(
                        "SELECT job_id, title, company, url, match_score, saved_at FROM saved_jobs WHERE job_id = ? OR job_id = ? LIMIT 1",
                        (clean_id, job_id),
                    ).fetchone()
                    if not row:
                        row = con.execute(
                            "SELECT job_id, title, company, link, match_score, saved_at FROM jobs WHERE job_id = ? OR job_id = ? LIMIT 1",
                            (clean_id, job_id),
                        ).fetchone()
                    if row:
                        title = clean_text(row[1])
                        company = clean_text(row[2])
                        url = row[3] or ""
                        match_score = row[4] or 85
                        saved_at = row[5] or utcnow_str()
                        job_record = {
                            "id": job_id,
                            "title": title,
                            "company": company,
                            "location": "India / Remote",
                            "work_arrangement": "Remote",
                            "employment_type": "Full-time",
                            "salary": "Not disclosed",
                            "experience_required": "1+ years",
                            "skills": extract_skills_from_text(f"{title} {company}"),
                            "posted_at": saved_at,
                            "source": "Local Verified Database (job_agent.db)",
                            "sources": [{"platform": "Local Verified Database (job_agent.db)", "url": url}],
                            "job_url": url,
                            "last_verified": saved_at,
                            "description": f"Verified opportunity for {title} at {company} preserved in local application database.",
                            "content_hash": compute_content_hash(title, company, "India / Remote"),
                            "score": match_score,
                        }
                        self._cached_jobs[job_id] = job_record
                        return dict(job_record)
            except Exception as exc:
                logger.warning(f"Error querying SQLite for job {job_id}: {exc}")

        return None

    def _fetch_from_local_vault(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Retrieve verified historical listings from local job_agent.db."""
        if not self.db_path.exists():
            return
        try:
            uri = f"file:{self.db_path.resolve()}?mode=ro"
            with sqlite3.connect(uri, uri=True, timeout=5.0) as con:
                sql = (
                    "SELECT job_id, title, company, url, match_score, saved_at "
                    "FROM saved_jobs "
                    "WHERE (title LIKE ? OR company LIKE ?) "
                    "ORDER BY saved_at DESC LIMIT ?"
                )
                cursor = con.execute(sql, (f"%{query}%", f"%{query}%", limit))
                rows = cursor.fetchall()
                if not rows and not query:
                    cursor = con.execute("SELECT job_id, title, company, url, match_score, saved_at FROM saved_jobs ORDER BY saved_at DESC LIMIT ?", (limit,))
                    rows = cursor.fetchall()

                for row in rows:
                    job_id, title, company, url, match_score, saved_at = row
                    self._add_or_merge_job({
                        "id": f"vault_{job_id}",
                        "title": title,
                        "company": company,
                        "location": "India / Remote",
                        "work_arrangement": "Remote / Hybrid",
                        "salary": "Competitive (Standard Industry)",
                        "experience_required": "1+ Years (Entry to Mid)",
                        "job_url": url or "",
                        "source": "Local Verified Database (job_agent.db)",
                        "posted_at": saved_at or "Verified in vault",
                        "last_verified": saved_at or utcnow_str(),
                        "score": match_score or 85,
                        "description": f"Verified opportunity for {title} at {company} preserved in local application database.",
                    }, jobs_map)
        except Exception as exc:
            logger.warning(f"Error querying local vault: {exc}")

    def _fetch_from_himalayas(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Query official public Himalayas REST API."""
        try:
            url = "https://himalayas.app/jobs/api/search"
            params = {"q": query or "engineer", "sort": "recent"}
            r = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                data = r.json()
                items = data.get("jobs", []) if isinstance(data, dict) else []
                for item in items[:limit]:
                    title = item.get("title") or "Untitled Position"
                    company = item.get("companyName") or "Hiring Company"
                    loc = item.get("location") or "Remote Worldwide"
                    apply_link = item.get("applicationLink") or f"https://himalayas.app/jobs/{item.get('slug', '')}"
                    salary = "Not disclosed"
                    if item.get("minSalary") and item.get("maxSalary"):
                        salary = f"${item['minSalary']:,} - ${item['maxSalary']:,} USD/yr"
                    elif item.get("minSalary"):
                        salary = f"From ${item['minSalary']:,} USD/yr"

                    self._add_or_merge_job({
                        "id": f"himalayas_{item.get('id') or item.get('slug')}",
                        "title": title,
                        "company": company,
                        "location": loc,
                        "work_arrangement": "Remote",
                        "salary": salary,
                        "experience_required": item.get("seniority") or "1-3 years",
                        "job_url": apply_link,
                        "source": "Himalayas Jobs",
                        "posted_at": item.get("pubDate") or utcnow_str(),
                        "last_verified": utcnow_str(),
                        "description": item.get("description", "") or item.get("excerpt", ""),
                    }, jobs_map)
        except Exception as exc:
            logger.warning(f"Himalayas API query notice: {exc}")

    def _fetch_from_remotive(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Query official public Remotive REST API."""
        try:
            url = "https://remotive.com/api/remote-jobs"
            params = {"search": query or "software", "limit": min(limit, 25)}
            r = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                data = r.json()
                items = data.get("jobs", [])
                for item in items[:limit]:
                    self._add_or_merge_job({
                        "id": f"remotive_{item.get('id')}",
                        "title": item.get("title", "Developer"),
                        "company": item.get("company_name", "Tech Startup"),
                        "location": item.get("candidate_required_location") or "Remote Worldwide",
                        "work_arrangement": "Remote",
                        "salary": item.get("salary") or "Not disclosed",
                        "experience_required": "See listing description",
                        "job_url": item.get("url", ""),
                        "source": "Remotive",
                        "posted_at": item.get("publication_date", "")[:10] if item.get("publication_date") else utcnow_str(),
                        "last_verified": utcnow_str(),
                        "description": item.get("description", ""),
                    }, jobs_map)
        except Exception as exc:
            logger.warning(f"Remotive API query notice: {exc}")

    def _fetch_from_jobicy(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Query official public Jobicy REST API."""
        try:
            url = "https://jobicy.com/api/v2/remote-jobs"
            params = {"count": min(limit, 20)}
            if query:
                params["tag"] = query
            r = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                data = r.json()
                items = data.get("jobs", [])
                for item in items[:limit]:
                    self._add_or_merge_job({
                        "id": f"jobicy_{item.get('id')}",
                        "title": item.get("jobTitle", "Engineer"),
                        "company": item.get("companyName", "Company"),
                        "location": item.get("jobGeo") or "Remote Worldwide",
                        "work_arrangement": "Remote",
                        "salary": f"${item.get('annualSalaryMin'):,} - ${item.get('annualSalaryMax'):,} {item.get('salaryCurrency', 'USD')}" if item.get('annualSalaryMin') else "Not disclosed",
                        "experience_required": item.get("jobLevel") or "Mid-Senior",
                        "job_url": item.get("url", ""),
                        "source": "Jobicy",
                        "posted_at": item.get("pubDate", "")[:10] if item.get("pubDate") else utcnow_str(),
                        "last_verified": utcnow_str(),
                        "description": item.get("jobDescription", ""),
                    }, jobs_map)
        except Exception as exc:
            logger.warning(f"Jobicy API query notice: {exc}")

    def _fetch_from_company_ats(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Query official public Greenhouse ATS boards for major engineering employers."""
        company_slugs = ["canonical", "cloudflare", "automattic"]
        for slug in company_slugs:
            if len(jobs_map) >= limit * 2:
                break
            try:
                url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
                r = requests.get(url, timeout=REQUEST_TIMEOUT)
                if r.status_code == 200:
                    data = r.json()
                    jobs = data.get("jobs", [])
                    company_name = slug.capitalize()
                    for j in jobs:
                        title = j.get("title") or ""
                        if query and query.lower() not in title.lower() and query.lower() not in slug:
                            continue
                        loc = j.get("location", {}).get("name") or "Remote / Global"
                        self._add_or_merge_job({
                            "id": f"gh_{slug}_{j.get('id')}",
                            "title": title,
                            "company": company_name,
                            "location": loc,
                            "work_arrangement": "Remote" if "remote" in loc.lower() else "Hybrid",
                            "salary": "Competitive (Direct Employer)",
                            "experience_required": "Mid-Senior Level",
                            "job_url": j.get("absolute_url") or "",
                            "source": f"Company Career Pages ({company_name})",
                            "posted_at": j.get("updated_at", "")[:10] if j.get("updated_at") else utcnow_str(),
                            "last_verified": utcnow_str(),
                            "description": f"Direct opening at {company_name} for {title}.",
                        }, jobs_map)
            except Exception as exc:
                logger.warning(f"Company ATS ({slug}) query notice: {exc}")

    def _fetch_from_legacy_feeds(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Query Arbeitnow and Muse via legacy job_sources module."""
        try:
            import job_sources
            feed_jobs, _ = job_sources.fetch_job_listings([query] if query else ["software"], muse_global_pages=1)
            for raw in feed_jobs[:limit]:
                title = raw.get("title") or "Position"
                company = raw.get("companyName") or "Company"
                url = raw.get("applicationLink") or raw.get("url") or ""
                loc = raw.get("location") or "Remote"
                source_name = raw.get("sourceName") or "Authorized Feed"

                self._add_or_merge_job({
                    "id": f"feed_{raw.get('guid') or raw.get('id')}",
                    "title": title,
                    "company": company,
                    "location": loc,
                    "work_arrangement": raw.get("workMode", "Remote"),
                    "salary": "Not disclosed",
                    "experience_required": "See listing",
                    "job_url": url,
                    "source": source_name,
                    "posted_at": "Recently posted",
                    "last_verified": utcnow_str(),
                    "description": raw.get("description", "") or raw.get("excerpt", ""),
                }, jobs_map)
        except Exception as exc:
            logger.warning(f"Legacy feeds query notice: {exc}")
