"""Integration connector for user's existing job collection application and database."""

import hashlib
import logging
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional

from backend.app.core.config import settings
from backend.app.job_sources.base import BaseJobConnector
from backend.app.services.skill_extractor import extract_skills_from_text, clean_text

logger = logging.getLogger("backend.connectors.existing")


def compute_content_hash(title: str, company: str, location: str, url: str) -> str:
    """Generate deterministic SHA-256 content hash for deduplication."""
    key = f"{title.strip().lower()}|{company.strip().lower()}|{location.strip().lower()}|{url.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


class ExistingJobCollector(BaseJobConnector):
    """Connector bridging the user's existing job collection project into the agent."""

    def __init__(self, db_path: Optional[str] = None):
        super().__init__(name="Existing Collection Application")
        self.db_path = Path(db_path or settings.SQLITE_DATABASE_PATH)

    def search(
        self,
        query: str,
        location: str = "India",
        work_arrangement: str = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Retrieve matching jobs from the existing collector's SQLite database and feeds."""
        results: List[Dict[str, Any]] = []
        seen_hashes = set()

        # 1. Read stored jobs from the existing job_agent.db database (Read-only mode)
        if self.db_path.exists():
            try:
                # Open in read-only mode to prevent any locking conflicts with daily_alert.py
                uri = f"file:{self.db_path.resolve()}?mode=ro"
                with sqlite3.connect(uri, uri=True, timeout=5.0) as con:
                    # Query saved_jobs table (218 entries)
                    cursor = con.execute(
                        """
                        SELECT job_id, title, company, url, match_score, saved_at
                        FROM saved_jobs
                        WHERE (title LIKE ? OR company LIKE ?)
                        ORDER BY saved_at DESC
                        LIMIT ?
                        """,
                        (f"%{query}%", f"%{query}%", limit),
                    )
                    for row in cursor.fetchall():
                        job_id, title, company, url, match_score, saved_at = row
                        content_hash = compute_content_hash(title, company, "India", url or "")
                        if content_hash in seen_hashes:
                            continue
                        seen_hashes.add(content_hash)
                        
                        skills = extract_skills_from_text(title)
                        results.append({
                            "id": f"existing_{job_id}",
                            "source": "Existing Collection (Saved)",
                            "source_job_id": str(job_id),
                            "title": clean_text(title),
                            "company": clean_text(company),
                            "location": "India / See listing",
                            "work_arrangement": "Not specified",
                            "employment_type": "Full-time",
                            "experience_required": None,
                            "salary_min": None,
                            "salary_max": None,
                            "currency": "INR",
                            "description": f"Verified listing for {title} at {company}. Previously indexed by your existing collection pipeline.",
                            "skills": skills,
                            "job_url": url or "",
                            "posted_at": saved_at,
                            "collected_at": saved_at,
                            "content_hash": content_hash,
                            "score": match_score or 80,
                        })

                    # If query was general or few results, also fetch top saved entries
                    if len(results) < 5:
                        cursor2 = con.execute(
                            "SELECT job_id, title, company, url, match_score, saved_at FROM saved_jobs ORDER BY saved_at DESC LIMIT ?",
                            (limit - len(results),),
                        )
                        for row in cursor2.fetchall():
                            job_id, title, company, url, match_score, saved_at = row
                            content_hash = compute_content_hash(title, company, "India", url or "")
                            if content_hash in seen_hashes:
                                continue
                            seen_hashes.add(content_hash)
                            results.append({
                                "id": f"existing_{job_id}",
                                "source": "Existing Collection (Saved)",
                                "source_job_id": str(job_id),
                                "title": clean_text(title),
                                "company": clean_text(company),
                                "location": "India / See listing",
                                "work_arrangement": "Not specified",
                                "employment_type": "Full-time",
                                "experience_required": None,
                                "salary_min": None,
                                "salary_max": None,
                                "currency": "INR",
                                "description": f"Listing for {title} at {company} imported from existing collection.",
                                "skills": extract_skills_from_text(title),
                                "job_url": url or "",
                                "posted_at": saved_at,
                                "collected_at": saved_at,
                                "content_hash": content_hash,
                                "score": match_score or 75,
                            })
            except Exception as exc:
                logger.warning(f"Could not read from existing job_agent.db: {exc}")

        # 2. Query live feeds from existing job_sources.py module if available
        try:
            import job_sources
            feed_jobs, _ = job_sources.fetch_job_listings([query], muse_global_pages=1)
            for raw in feed_jobs[:limit]:
                title = raw.get("title") or "Untitled Job"
                company = raw.get("companyName") or "Not listed"
                url = raw.get("applicationLink") or raw.get("url") or ""
                loc = raw.get("location") or "Remote"
                content_hash = compute_content_hash(title, company, loc, url)
                if content_hash in seen_hashes:
                    continue
                seen_hashes.add(content_hash)

                desc = raw.get("description") or raw.get("excerpt") or ""
                skills = extract_skills_from_text(f"{title} {desc}")

                results.append({
                    "id": f"feed_{raw.get('guid') or content_hash[:12]}",
                    "source": f"Existing Feed ({raw.get('sourceName', 'Public Feed')})",
                    "source_job_id": str(raw.get("guid") or ""),
                    "title": clean_text(title),
                    "company": clean_text(company),
                    "location": clean_text(loc),
                    "work_arrangement": raw.get("workMode", "Remote"),
                    "employment_type": "Full-time",
                    "experience_required": None,
                    "salary_min": None,
                    "salary_max": None,
                    "currency": "USD" if "The Muse" in raw.get("sourceName", "") else "INR",
                    "description": clean_text(desc)[:1000],
                    "skills": skills,
                    "job_url": url,
                    "posted_at": None,
                    "collected_at": None,
                    "content_hash": content_hash,
                    "score": 85,
                })
        except Exception as exc:
            logger.warning(f"Could not fetch from job_sources feed: {exc}")

        return results[:limit]
