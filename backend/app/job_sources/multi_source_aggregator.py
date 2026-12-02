"""Multi-source job aggregator querying authorized public APIs, local vault, and ATS boards.

Integrates backend-configured Greenhouse, Ashby, and Lever boards via `token_loader`,
preserves existing public job feeds and local vault, deduplicates via SHA-256,
and ensures zero candidate PII is sent in outbound provider requests.
"""

import hashlib
import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import requests

from backend.app.core.config import settings
from backend.app.job_sources.sources_registry import resolve_platform_entry, PLATFORM_CATALOG
from backend.app.job_sources.token_loader import token_loader, TokenConfigLoader
from backend.app.services.skill_extractor import extract_skills_from_text, clean_text

logger = logging.getLogger("backend.job_sources.aggregator")

REQUEST_TIMEOUT = 10

_QUERY_STOPWORDS = {"and", "or", "the", "a", "an", "in", "at", "for", "with", "of", "to", "on"}
_INDIA_CITIES = {
    "india", "bengaluru", "bangalore", "delhi", "new delhi", "ncr", "delhi ncr",
    "mumbai", "pune", "hyderabad", "chennai", "kolkata", "noida", "gurgaon",
    "gurugram", "shimla", "ahmedabad", "jaipur", "kochi", "chandigarh",
}


def utcnow_str() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def compute_content_hash(title: str, company: str, location: str) -> str:
    """Generate deterministic SHA-256 content hash for deduplication based on role core."""
    key = f"{title.strip().lower()}|{company.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _tokenize_query(query: str) -> List[str]:
    tokens = re.findall(r"[a-zA-Z0-9+#.\-]+", (query or "").lower())
    return [t for t in tokens if len(t) >= 2 and t not in _QUERY_STOPWORDS]


def _matches_query(job: Dict[str, Any], query: str) -> bool:
    clean_q = (query or "").strip().lower()
    if not clean_q:
        return True

    haystack = " ".join([
        str(job.get("title") or ""),
        str(job.get("company") or ""),
        str(job.get("description") or ""),
        " ".join(str(s) for s in (job.get("skills") or [])),
    ]).lower()

    if clean_q in haystack:
        return True

    tokens = _tokenize_query(clean_q)
    if not tokens:
        return True

    # Require at least one meaningful token match; prefer title/skills matches later during ranking
    return any(tok in haystack for tok in tokens)


def _matches_location(job: Dict[str, Any], location: Optional[str]) -> bool:
    clean_loc = (location or "").strip().lower()
    if not clean_loc or clean_loc in ("any", "all", "worldwide", "global"):
        return True

    job_loc = str(job.get("location") or "").lower()
    job_arr = str(job.get("work_arrangement") or "").lower()
    combined = f"{job_loc} {job_arr}"

    if clean_loc == "remote":
        return any(term in combined for term in ("remote", "worldwide", "anywhere", "global"))

    # Match exact city/country token
    loc_parts = [p.strip() for p in re.split(r"[,/]+", clean_loc) if p.strip()]
    if any(part in combined for part in loc_parts):
        return True

    # If user requested India or an Indian city, allow remote-anywhere / India-eligible remote roles
    is_india_query = any(part in _INDIA_CITIES for part in loc_parts)
    if is_india_query and any(term in combined for term in ("remote", "worldwide", "anywhere", "global", "apac")):
        # Exclude explicitly US-only / EU-only remote tags
        if any(excl in job_loc for excl in ("us only", "usa only", "united states only", "uk only", "eu only", "canada only")):
            return False
        return True

    return False


class MultiSourceJobAggregator:
    """Unified engine to search across authorized job feeds with transparency and deduplication."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        token_loader_instance: Optional[TokenConfigLoader] = None,
    ):
        self.db_path = Path(db_path or settings.SQLITE_DATABASE_PATH)
        self.token_loader = token_loader_instance or token_loader
        self._cached_jobs: Dict[str, Dict[str, Any]] = {}

    def search(
        self,
        query: str,
        location: str = "Remote",
        work_arrangement: Optional[str] = None,
        requested_sources: Optional[List[str]] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Query all requested connected sources, deduplicate, and compile transparency report.

        Never sends candidate PII (name, email, phone, resume, or profile) in outbound requests.
        """
        clean_query = (query or "").strip()
        clean_location = (location or "").strip()
        jobs_map: Dict[str, Dict[str, Any]] = {}
        sources_searched: List[str] = []
        sources_unavailable: List[Dict[str, Any]] = []
        provider_statuses: Dict[str, Dict[str, Any]] = {}

        all_catalog = PLATFORM_CATALOG
        targets = [s.lower() for s in requested_sources] if requested_sources else list(all_catalog.keys())

        # Classify platforms and resolve dynamic backend token status
        connected_targets = set()
        for src_id in targets:
            if src_id not in all_catalog:
                continue
            info = resolve_platform_entry(src_id, loader=self.token_loader)
            provider_statuses[src_id] = {
                "id": info["id"],
                "name": info["name"],
                "status": info["status"],
                "status_label": info.get("status_label", info["status"]),
                "is_connected": info["is_connected"],
            }
            if info["is_connected"]:
                connected_targets.add(src_id)
                sources_searched.append(info["name"])
            else:
                sources_unavailable.append({
                    "id": info["id"],
                    "name": info["name"],
                    "status": info["status"],
                    "status_label": info.get("status_label", info["status"]),
                    "reason": info["compliance_note"],
                    "access_method": info["access_method"],
                })

        # 1. Local Verified Vault (job_agent.db)
        if "local_vault" in connected_targets:
            self._fetch_from_local_vault(clean_query, limit, jobs_map)

        # 2. Backend-configured ATS token sources (Greenhouse, Ashby, Lever)
        for ats_id, fetcher in (
            ("greenhouse", self._fetch_from_greenhouse),
            ("ashby", self._fetch_from_ashby),
            ("lever", self._fetch_from_lever),
        ):
            if ats_id in connected_targets:
                ok, fetched_count, reason = fetcher(clean_query, limit, jobs_map)
                info = resolve_platform_entry(ats_id, loader=self.token_loader)
                if not ok:
                    if info["name"] in sources_searched:
                        sources_searched.remove(info["name"])
                    provider_statuses[ats_id]["status"] = "access_unavailable"
                    provider_statuses[ats_id]["status_label"] = "Access unavailable"
                    provider_statuses[ats_id]["is_connected"] = False
                    sources_unavailable.append({
                        "id": ats_id,
                        "name": info["name"],
                        "status": "access_unavailable",
                        "status_label": "Access unavailable",
                        "reason": reason or "Configured board endpoints could not be reached or denied access.",
                        "access_method": info["access_method"],
                    })
                else:
                    provider_statuses[ats_id]["jobs_fetched"] = fetched_count

        # 3. Public Remote APIs
        if "himalayas" in connected_targets:
            self._fetch_from_himalayas(clean_query, limit, jobs_map)

        if "remotive" in connected_targets:
            self._fetch_from_remotive(clean_query, limit, jobs_map)

        if "jobicy" in connected_targets:
            self._fetch_from_jobicy(clean_query, limit, jobs_map)

        if "company_careers" in connected_targets:
            self._fetch_from_company_ats(clean_query, limit, jobs_map)

        if "arbeitnow" in connected_targets or "themuse" in connected_targets:
            self._fetch_from_legacy_feeds(clean_query, limit, jobs_map)

        results = list(jobs_map.values())

        # Local query & location filtering (ensures ATS boards and multi-word queries match accurately)
        if clean_query:
            query_filtered = [j for j in results if _matches_query(j, clean_query)]
            if query_filtered:
                results = query_filtered

        if clean_location:
            loc_filtered = [j for j in results if _matches_location(j, clean_location)]
            if loc_filtered:
                results = loc_filtered

        # Filter by work arrangement if requested
        if work_arrangement and work_arrangement.lower() not in ("all", "any", ""):
            arr_filtered = [
                j for j in results
                if work_arrangement.lower() in (j.get("work_arrangement") or "").lower()
            ]
            if arr_filtered or work_arrangement.lower() in ("hybrid", "on-site"):
                results = arr_filtered

        return {
            "query": clean_query,
            "location": clean_location or "Any",
            "sources_searched": sources_searched,
            "sources_unavailable": sources_unavailable,
            "provider_statuses": list(provider_statuses.values()),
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
            existing = jobs_map[content_hash]
            existing_sources = existing.get("sources", [])
            if not any(s.get("platform") == source_name for s in existing_sources):
                existing_sources.append({
                    "platform": source_name,
                    "url": url,
                })
            existing["sources"] = existing_sources
            return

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
            "description": clean_text(raw_job.get("description", ""))[:1200],
            "content_hash": content_hash,
            "score": raw_job.get("score") or 85,
        }
        jobs_map[content_hash] = job_record
        self._cached_jobs[job_id] = job_record
        self._cached_jobs[content_hash] = job_record

    def get_job_by_id(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a genuine job listing by its ID from memory cache or local database."""
        if job_id in self._cached_jobs:
            return dict(self._cached_jobs[job_id])

        clean_id = job_id.replace("vault_", "").replace("existing_", "")
        if clean_id in self._cached_jobs:
            return dict(self._cached_jobs[clean_id])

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

    def _fetch_from_greenhouse(
        self, query: str, limit: int, jobs_map: Dict[str, Any]
    ) -> Tuple[bool, int, Optional[str]]:
        """Query Greenhouse public job board feeds configured in `tokens/`.

        Sends zero candidate PII and never logs raw board tokens.
        """
        cfg = self.token_loader.get_provider_config("greenhouse")
        entries = cfg.get("entries", [])
        hosts = cfg.get("endpoints") or {}
        if not entries:
            return False, 0, cfg.get("reason")

        succeeded = 0
        failed = 0
        added = 0

        for entry in entries:
            if added >= limit * 2:
                break
            board_token = entry["identifier"]
            company_name = entry["name"]
            host_key = entry.get("host", "us")
            base_url = hosts.get(host_key) or hosts.get("us") or "https://boards-api.greenhouse.io/v1/boards"
            url = f"{base_url}/{board_token}/jobs"
            try:
                # Only public query parameter supported by Greenhouse board API (`content=true`); zero PII sent
                r = requests.get(url, params={"content": "true"}, timeout=REQUEST_TIMEOUT)
                if r.status_code == 200:
                    succeeded += 1
                    data = r.json()
                    jobs = data.get("jobs", []) if isinstance(data, dict) else []
                    for j in jobs:
                        title = j.get("title") or ""
                        if not title:
                            continue
                        loc = (j.get("location") or {}).get("name") or "See listing"
                        desc = j.get("content") or f"Direct opening at {company_name} for {title}."
                        job_obj = {
                            "id": f"gh_{company_name.lower().replace(' ', '_')}_{j.get('id')}",
                            "title": title,
                            "company": company_name,
                            "location": loc,
                            "work_arrangement": "Remote" if "remote" in loc.lower() else "Hybrid / On-site",
                            "salary": "Not disclosed",
                            "experience_required": "See listing description",
                            "job_url": j.get("absolute_url") or "",
                            "source": f"Greenhouse ({company_name})",
                            "posted_at": str(j.get("updated_at") or "")[:10] or utcnow_str(),
                            "last_verified": utcnow_str(),
                            "description": desc,
                        }
                        if not query or _matches_query(job_obj, query):
                            self._add_or_merge_job(job_obj, jobs_map)
                            added += 1
                else:
                    failed += 1
                    logger.info(f"Greenhouse board unavailable for {company_name}: HTTP {r.status_code}")
            except Exception as exc:
                failed += 1
                logger.warning(f"Greenhouse fetch failed for {company_name}: {type(exc).__name__}")

        if succeeded == 0 and failed > 0:
            return False, 0, "Greenhouse boards could not be reached or returned non-200 responses."
        return True, added, None

    def _fetch_from_ashby(
        self, query: str, limit: int, jobs_map: Dict[str, Any]
    ) -> Tuple[bool, int, Optional[str]]:
        """Query Ashby public job board feeds configured in `tokens/`.

        Sends zero candidate PII and never logs raw board slugs.
        """
        cfg = self.token_loader.get_provider_config("ashby")
        entries = cfg.get("entries", [])
        endpoint = cfg.get("endpoints") or "https://api.ashbyhq.com/posting-api/job-board"
        if not entries:
            return False, 0, cfg.get("reason")

        succeeded = 0
        failed = 0
        added = 0

        for entry in entries:
            if added >= limit * 2:
                break
            slug = entry["identifier"]
            company_name = entry["name"]
            url = f"{endpoint}/{slug}"
            try:
                r = requests.get(url, params={"includeCompensation": "true"}, timeout=REQUEST_TIMEOUT)
                if r.status_code == 200:
                    succeeded += 1
                    data = r.json()
                    jobs = data.get("jobs", []) if isinstance(data, dict) else []
                    for j in jobs:
                        title = j.get("title") or ""
                        if not title:
                            continue
                        loc = j.get("location") or ("Remote" if j.get("isRemote") else "See listing")
                        is_remote = bool(j.get("isRemote")) or "remote" in str(loc).lower()
                        workplace = j.get("workplaceType") or ("Remote" if is_remote else "Hybrid / On-site")
                        comp = j.get("compensation") or {}
                        salary = comp.get("compensationTierSummary") if isinstance(comp, dict) else None
                        desc = j.get("descriptionPlain") or j.get("descriptionHtml") or f"Direct opening at {company_name} for {title}."
                        job_obj = {
                            "id": f"ashby_{company_name.lower().replace(' ', '_')}_{j.get('id') or hash(title) & 0xfffffff}",
                            "title": title,
                            "company": company_name,
                            "location": loc,
                            "work_arrangement": workplace,
                            "employment_type": j.get("employmentType") or "Full-time",
                            "salary": salary or "Not disclosed",
                            "experience_required": "See listing description",
                            "job_url": j.get("jobUrl") or j.get("applyUrl") or "",
                            "source": f"Ashby ({company_name})",
                            "posted_at": str(j.get("publishedAt") or "")[:10] or utcnow_str(),
                            "last_verified": utcnow_str(),
                            "description": desc,
                        }
                        if not query or _matches_query(job_obj, query):
                            self._add_or_merge_job(job_obj, jobs_map)
                            added += 1
                else:
                    failed += 1
                    logger.info(f"Ashby board unavailable for {company_name}: HTTP {r.status_code}")
            except Exception as exc:
                failed += 1
                logger.warning(f"Ashby fetch failed for {company_name}: {type(exc).__name__}")

        if succeeded == 0 and failed > 0:
            return False, 0, "Ashby boards could not be reached or returned non-200 responses."
        return True, added, None

    def _fetch_from_lever(
        self, query: str, limit: int, jobs_map: Dict[str, Any]
    ) -> Tuple[bool, int, Optional[str]]:
        """Query Lever public postings feeds configured in `tokens/`.

        Sends zero candidate PII and never logs raw board slugs.
        """
        cfg = self.token_loader.get_provider_config("lever")
        entries = cfg.get("entries", [])
        endpoint = cfg.get("endpoints") or "https://api.lever.co/v0/postings"
        if not entries:
            return False, 0, cfg.get("reason")

        succeeded = 0
        failed = 0
        added = 0

        for entry in entries:
            if added >= limit * 2:
                break
            slug = entry["identifier"]
            company_name = entry["name"]
            url = f"{endpoint}/{slug}"
            try:
                r = requests.get(url, params={"mode": "json"}, timeout=REQUEST_TIMEOUT)
                if r.status_code == 200:
                    succeeded += 1
                    jobs = r.json()
                    if not isinstance(jobs, list):
                        jobs = []
                    for j in jobs:
                        title = j.get("text") or ""
                        if not title:
                            continue
                        cats = j.get("categories") or {}
                        loc = cats.get("location") or "See listing"
                        commitment = cats.get("commitment") or "Full-time"
                        workplace = j.get("workplaceType") or ("Remote" if "remote" in str(loc).lower() else "Hybrid / On-site")
                        created_ms = j.get("createdAt")
                        posted_at = utcnow_str()[:10]
                        if isinstance(created_ms, (int, float)) and created_ms > 0:
                            posted_at = datetime.fromtimestamp(created_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
                        desc = j.get("descriptionPlain") or j.get("description") or f"Direct opening at {company_name} for {title}."
                        job_obj = {
                            "id": f"lever_{company_name.lower().replace(' ', '_')}_{j.get('id')}",
                            "title": title,
                            "company": company_name,
                            "location": loc,
                            "work_arrangement": str(workplace).capitalize(),
                            "employment_type": commitment,
                            "salary": "Not disclosed",
                            "experience_required": "See listing description",
                            "job_url": j.get("hostedUrl") or j.get("applyUrl") or "",
                            "source": f"Lever ({company_name})",
                            "posted_at": posted_at,
                            "last_verified": utcnow_str(),
                            "description": desc,
                        }
                        if not query or _matches_query(job_obj, query):
                            self._add_or_merge_job(job_obj, jobs_map)
                            added += 1
                else:
                    failed += 1
                    logger.info(f"Lever board unavailable for {company_name}: HTTP {r.status_code}")
            except Exception as exc:
                failed += 1
                logger.warning(f"Lever fetch failed for {company_name}: {type(exc).__name__}")

        if succeeded == 0 and failed > 0:
            return False, 0, "Lever boards could not be reached or returned non-200 responses."
        return True, added, None

    def _fetch_from_local_vault(self, query: str, limit: int, jobs_map: Dict[str, Any]):
        """Retrieve verified historical listings from local job_agent.db."""
        if not self.db_path.exists():
            return
        try:
            uri = f"file:{self.db_path.resolve()}?mode=ro"
            with sqlite3.connect(uri, uri=True, timeout=5.0) as con:
                tokens = _tokenize_query(query)
                if tokens:
                    clauses = " OR ".join("(title LIKE ? OR company LIKE ?)" for _ in tokens)
                    params = []
                    for tok in tokens:
                        like_val = f"%{tok}%"
                        params.extend([like_val, like_val])
                    params.append(limit)
                    sql = (
                        f"SELECT job_id, title, company, url, match_score, saved_at "
                        f"FROM saved_jobs WHERE ({clauses}) ORDER BY saved_at DESC LIMIT ?"
                    )
                    rows = con.execute(sql, params).fetchall()
                else:
                    rows = con.execute(
                        "SELECT job_id, title, company, url, match_score, saved_at FROM saved_jobs ORDER BY saved_at DESC LIMIT ?",
                        (limit,),
                    ).fetchall()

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
        """Query official public Greenhouse ATS boards for global remote employers."""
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
                        if not title:
                            continue
                        loc = j.get("location", {}).get("name") or "Remote / Global"
                        job_obj = {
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
                        }
                        if not query or _matches_query(job_obj, query):
                            self._add_or_merge_job(job_obj, jobs_map)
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
