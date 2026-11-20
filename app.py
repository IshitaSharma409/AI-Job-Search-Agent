"""India-first job search: general search and resume-based recommendations."""

from __future__ import annotations

import html
import re
import sqlite3
from datetime import datetime, timezone
from io import BytesIO
from typing import Any
from urllib.parse import quote_plus

import requests
import streamlit as st
from docx import Document
from pypdf import PdfReader
from groq_matching import groq_is_configured, groq_settings, match_jobs_with_groq
from semantic_matching import embed_resume_profile, semantic_rank_jobs


st.set_page_config(page_title="India Job Finder", page_icon="🔎", layout="wide")

API_URL = "https://jobs.peopleseek.ai/api/v1/jobs"
DATABASE_PATH = "job_agent.db"
REQUEST_TIMEOUT = 20

# Canonical skill names and common resume/job-ad variants.
SKILL_ALIASES = {
    "Python": ["python"],
    "SQL": ["sql", "mysql", "postgresql", "postgres"],
    "Data analysis": ["data analysis", "data analytics", "data analyst", "analytics"],
    "Machine learning": ["machine learning", "supervised learning", "unsupervised learning", " ml ", "ml engineer"],
    "Deep learning": ["deep learning", "neural network", "neural networks"],
    "Artificial intelligence": ["artificial intelligence", "ai/ml", " ai "],
    "Generative AI": ["generative ai", "gen ai", "llm", "large language model"],
    "Natural language processing": ["natural language processing", "nlp"],
    "Computer vision": ["computer vision", "opencv"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch", "torch"],
    "Keras": ["keras"],
    "Scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Statistics": ["statistics", "statistical", "probability"],
    "Data visualization": ["data visualization", "power bi", "tableau", "matplotlib", "seaborn"],
    "Excel": ["excel", "spreadsheets"],
    "Java": ["java"],
    "JavaScript": ["javascript", "typescript"],
    "C++": ["c++"],
    "C#": ["c#", "c sharp"],
    "React": ["react", "react.js", "reactjs"],
    "HTML/CSS": ["html", "css"],
    "Node.js": ["node.js", "nodejs"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"],
    "Google Cloud": ["google cloud", "gcp"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git", "github", "gitlab"],
    "Linux": ["linux"],
    "LangChain": ["langchain"],
    "LangGraph": ["langgraph"],
    "ChromaDB": ["chromadb", "chroma db"],
    "Feature engineering": ["feature engineering", "feature selection"],
    "Hyperparameter tuning": ["hyperparameter tuning", "hyperparameter optimization", "parameter tuning"],
    "Sentence Transformers": ["sentence-transformers", "sentence transformers"],
    "SQLite": ["sqlite"],
    "MySQL": ["mysql"],
    "Communication": ["communication", "written communication", "presentation"],
    "Project management": ["project management", "project manager", "scrum", "agile"],
    "Sales": ["sales", "business development"],
    "Customer support": ["customer support", "customer service", "customer success"],
    "Marketing": ["marketing", "seo", "content marketing", "social media"],
    "Human resources": ["human resources", "recruitment", "talent acquisition", "hr "],
    "Finance": ["finance", "accounting", "financial analysis"],
    "Design": ["figma", "ui/ux", "user experience", "graphic design"],
    "Healthcare": ["healthcare", "nursing", "clinical"],
    "Teaching": ["teaching", "education", "curriculum"],
}

SKILL_SEARCH_GROUPS = [
    ("machine learning", ["Machine learning", "Deep learning", "Artificial intelligence", "Python"]),
    ("data analyst", ["Data analysis", "SQL", "Python", "Excel"]),
    ("software developer", ["Python", "Java", "JavaScript", "React", "AWS"]),
    ("marketing", ["Marketing", "Communication", "Sales"]),
    ("finance", ["Finance", "Excel", "SQL"]),
    ("designer", ["Design", "Communication"]),
    ("teacher", ["Teaching", "Communication"]),
    ("project manager", ["Project management", "Communication", "Agile"]),
    ("human resources", ["Human resources", "Communication"]),
    ("customer support", ["Customer support", "Communication"]),
]

EMPLOYMENT_OPTIONS = {
    "Any type": None,
    "Full-time": "full_time",
    "Part-time": "part_time",
    "Contract": "contract",
    "Internship": "internship",
    "Temporary": "temporary",
}
ARRANGEMENT_OPTIONS = {
    "Any arrangement": None,
    "Remote": "remote",
    "Hybrid": "hybrid",
    "On-site": "on_site",
}


def init_db() -> None:
    with sqlite3.connect(DATABASE_PATH) as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS saved_jobs (
                job_id TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT,
                match_score INTEGER, saved_at TEXT
            )"""
        )
        # Carry forward jobs saved by the previous version of the project.
        old_table = con.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'"
        ).fetchone()
        if old_table:
            old_columns = {
                row[1] for row in con.execute("PRAGMA table_info(jobs)").fetchall()
            }
            if {"job_id", "title", "company", "link", "match_score", "saved_at"} <= old_columns:
                con.execute(
                    """INSERT OR IGNORE INTO saved_jobs
                       (job_id,title,company,url,match_score,saved_at)
                       SELECT job_id,title,company,link,match_score,saved_at FROM jobs"""
                )


def clean_text(value: Any) -> str:
    value = html.unescape(re.sub(r"<[^>]*>", " ", str(value or "")))
    return re.sub(r"\s+", " ", value).strip()


def extract_resume_text(uploaded_file) -> str:
    raw = uploaded_file.getvalue()
    if uploaded_file.name.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    document = Document(BytesIO(raw))
    paragraphs = [p.text for p in document.paragraphs]
    for table in document.tables:
        paragraphs.extend(cell.text for row in table.rows for cell in row.cells)
    return "\n".join(paragraphs)


def find_skills(text: str) -> list[str]:
    # PDFs often wrap a phrase onto two lines or use invisible/Unicode hyphens.
    normalized = text.replace("\u00ad", "")
    normalized = re.sub(r"[\u2010\u2011\u2012\u2013\u2014]", "-", normalized)
    normalized = re.sub(r"-\s*\n\s*", "-", normalized)
    normalized = re.sub(r"\s+", " ", normalized).lower()
    normalized = f" {normalized} "
    found = []
    for skill, aliases in SKILL_ALIASES.items():
        if any(alias in normalized for alias in aliases):
            found.append(skill)
    return found


def resume_search_queries(skills: list[str]) -> list[str]:
    skill_set = {s.lower() for s in skills}
    queries = []
    for query, related in SKILL_SEARCH_GROUPS:
        if any(skill.lower() in skill_set for skill in related):
            queries.append(query)
    if not queries and skills:
        queries = [" ".join(skills[:4])]
    # Keep resume-driven searches focused and avoid excessive API requests.
    return queries[:5]


def _job_id(job: dict[str, Any]) -> str:
    return str(job.get("id") or job.get("slug") or job.get("canonicalUrl") or job.get("applyUrl") or "")


def deduplicate_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique_jobs = {}
    for job in jobs:
        key = tuple(
            re.sub(r"\W+", " ", str(job[field]).lower()).strip()
            for field in ("title", "company", "location", "arrangement")
        )
        unique_jobs.setdefault(key, job)
    return list(unique_jobs.values())


def normalize_job(job: dict[str, Any]) -> dict[str, Any]:
    company = job.get("company") or {}
    source = job.get("source") or {}
    location = job.get("location") or job.get("locations") or "India / see listing"
    def location_name(item: Any) -> str:
        if isinstance(item, dict):
            parts = [
                item.get("raw"),
                item.get("name"),
                item.get("cityName"),
                item.get("regionName"),
                item.get("countryName"),
            ]
            return clean_text(next((str(part) for part in parts if part), "See listing"))
        return clean_text(item)

    if isinstance(location, list):
        location = ", ".join(dict.fromkeys(location_name(item) for item in location if item))
    else:
        location = location_name(location)
    work = str(job.get("workArrangement") or job.get("work_arrangement") or "Not specified")
    mode = {"on_site": "On-site", "onsite": "On-site", "remote": "Remote", "hybrid": "Hybrid"}.get(work.lower(), work.title())
    verification = job.get("verification") or {}
    eligibility = job.get("remoteEligibility") or job.get("remote_eligibility") or ""
    eligible_countries = job.get("eligibleCountries") or job.get("eligible_countries") or []
    if isinstance(eligible_countries, str):
        eligible_countries = [eligible_countries]
    return {
        "id": _job_id(job),
        "title": clean_text(job.get("title") or job.get("name") or "Untitled job"),
        "company": clean_text(company.get("name") if isinstance(company, dict) else company) or "Company not listed",
        "location": clean_text(location),
        "arrangement": mode,
        "employment": clean_text(job.get("employmentType") or job.get("employment_type") or "Not specified"),
        "description": clean_text(job.get("description") or job.get("summary") or job.get("text") or ""),
        "url": job.get("applyUrl") or job.get("apply_url") or job.get("canonicalUrl") or job.get("canonical_url") or "",
        "source": clean_text(source.get("name") if isinstance(source, dict) else source) or "Peopleseek job index",
        "source_url": (source.get("attributionUrl") or source.get("url") or "") if isinstance(source, dict) else "",
        "attribution": clean_text(source.get("attributionText") if isinstance(source, dict) else ""),
        "verified": clean_text(verification.get("lastVerifiedAt") if isinstance(verification, dict) else ""),
        "eligibility": str(eligibility),
        "eligible_countries": [str(x).upper() for x in eligible_countries],
    }


@st.cache_data(ttl=600, show_spinner=False)
def search_jobs(
    query: str,
    arrangement: str | None,
    employment: str | None,
    limit_per_query: int = 50,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Search India postings and remote roles explicitly open to Indian applicants."""
    # Remote searches use eligible_country; on-site/hybrid use country. For Any,
    # make both requests to include local listings and remote roles open to India.
    place_filters: list[dict[str, str]]
    if arrangement == "remote":
        place_filters = [{"eligible_country": "IN"}]
    elif arrangement in ("hybrid", "on_site"):
        place_filters = [{"country": "IN"}]
    else:
        place_filters = [{"country": "IN"}, {"eligible_country": "IN"}]

    all_jobs: dict[str, dict[str, Any]] = {}
    errors = []
    for place_filter in place_filters:
        params: dict[str, Any] = {"q": query, "limit": limit_per_query, **place_filter}
        if arrangement:
            params["work_arrangement"] = arrangement
        if employment:
            params["employment_type"] = employment
        try:
            response = requests.get(API_URL, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            body = response.json()
            if not body.get("ok", True):
                raise ValueError((body.get("error") or {}).get("message", "Job source returned an error"))
            data = body.get("data") or {}
            jobs = data.get("jobs", []) if isinstance(data, dict) else []
            for raw_job in jobs:
                normalized = normalize_job(raw_job)
                if normalized["id"]:
                    all_jobs[normalized["id"]] = normalized
        except (requests.RequestException, ValueError) as exc:
            errors.append(str(exc))
    # Collapse feed duplicates that have different IDs but the same role, company,
    # location, and arrangement.
    return deduplicate_jobs(list(all_jobs.values())), errors


def score_job(job: dict[str, Any], skills: list[str]) -> tuple[int, list[str]]:
    searchable = f"{job['title']} {job['company']} {job['description']}".lower()
    matches = []
    for skill in skills:
        aliases = SKILL_ALIASES.get(skill, [skill.lower()])
        if any(alias in f" {searchable} " for alias in aliases):
            matches.append(skill)
    score = round(100 * len(matches) / max(len(skills), 1))
    # Role/title relevance gets a modest tie-break boost without inventing skill matches.
    if any(word in searchable for word in ("intern", "junior", "graduate", "entry level")):
        score = min(100, score + 3)
    return score, matches


def save_jobs(jobs: list[dict[str, Any]]) -> int:
    saved = 0
    with sqlite3.connect(DATABASE_PATH) as con:
        for job in jobs:
            cur = con.execute(
                "INSERT OR IGNORE INTO saved_jobs (job_id,title,company,url,match_score,saved_at) VALUES (?,?,?,?,?,?)",
                (job["id"], job["title"], job["company"], job["url"], job.get("score"), datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            saved += cur.rowcount
    return saved


def load_saved_jobs() -> list[tuple]:
    with sqlite3.connect(DATABASE_PATH) as con:
        return con.execute("SELECT title,company,url,match_score,saved_at FROM saved_jobs ORDER BY saved_at DESC LIMIT 100").fetchall()


def display_jobs(
    jobs: list[dict[str, Any]], show_match: bool = False, compact: bool = True,
) -> None:
    for job in jobs:
        with st.container(border=True):
            st.subheader(job["title"])
            st.write(f"**Company:** {job['company']}  ·  **Location:** {job['location']}")
            st.write(f"**Work arrangement:** {job['arrangement']}  ·  **Employment:** {job['employment']}")
            st.markdown(f"**Source site:** {job['source']}")
            if job["arrangement"] == "Remote" and job["eligibility"].lower() == "unknown":
                st.warning("The listing does not say whether remote work is allowed from India. Confirm eligibility before applying.")
            elif job["eligible_countries"] and "IN" not in job["eligible_countries"] and job["eligibility"].lower() == "countries":
                st.caption("The listing has country restrictions; confirm India is included before applying.")
            if show_match:
                st.write(f"**Resume match score:** {job['score']}% ({len(job['matched_skills'])} matching skills)")
                if job.get("semantic_score") is not None:
                    st.caption(f"Semantic similarity: {job['semantic_score']}% · Exact skill score: {job.get('keyword_score', 0)}%")
                if job["matched_skills"]:
                    st.caption("Matched: " + ", ".join(job["matched_skills"]))
                if job.get("explanation"):
                    st.caption(job["explanation"])
            if not compact and job["description"]:
                st.write(job["description"][:700] + ("…" if len(job["description"]) > 700 else ""))
            cols = st.columns([1, 1, 2])
            if job["url"]:
                cols[0].link_button("View / apply", job["url"])
            if job["source_url"]:
                cols[1].link_button("Source site", job["source_url"])
            if job["verified"]:
                cols[2].caption(f"Last verified: {job['verified']}")
            if not compact and job["attribution"]:
                st.caption(job["attribution"])


def render_result_controls(
    jobs: list[dict[str, Any]], key_prefix: str, show_match: bool = False,
) -> None:
    if not jobs:
        return
    sources = sorted({job["source"] for job in jobs})
    source_cols = st.columns([2, 1, 1])
    selected_sources = source_cols[0].multiselect(
        "Filter by source site", sources, default=sources, key=f"{key_prefix}_sources"
    )
    view = source_cols[1].selectbox(
        "Result layout", ["Compact", "Detailed"], key=f"{key_prefix}_layout"
    )
    count = source_cols[2].selectbox(
        "Listings to show", [5, 10, 20, 50], index=1, key=f"{key_prefix}_count"
    )
    filtered = [job for job in jobs if job["source"] in selected_sources]
    visible = filtered[:count]
    st.caption(f"Showing {len(visible)} of {len(filtered)} listings · {len(sources)} source site(s)")
    display_jobs(visible, show_match=show_match, compact=(view == "Compact"))


def board_search_links(query: str, city: str = "India") -> None:
    q, loc = quote_plus(query), quote_plus(city)
    cols = st.columns(3)
    cols[0].link_button("Search LinkedIn", f"https://www.linkedin.com/jobs/search/?keywords={q}&location={loc}")
    cols[1].link_button("Search Indeed India", f"https://in.indeed.com/jobs?q={q}&l={loc}")
    cols[2].link_button("Search Naukri", f"https://www.naukri.com/{quote_plus(query.lower().replace(' ', '-'))}-jobs")
    st.caption("These buttons open the job boards. Their private listings are not scraped by this app.")


init_db()
st.title("India Job Finder")
st.write("Search jobs across India, or upload a resume to find and rank suitable openings.")
if groq_is_configured():
    _, active_model = groq_settings()
    st.caption(f"Job listings: Peopleseek public index · local Sentence Transformers + ChromaDB embeddings · Groq + LangChain + LangGraph ({active_model})")
else:
    st.caption("Job listings: Peopleseek public index · local Sentence Transformers + ChromaDB embeddings · Groq matching is optional")

mode = st.radio("Choose what you want to do", ["Search all jobs", "Find jobs from my resume"], horizontal=True)
arrangement_label = st.selectbox("Work arrangement", list(ARRANGEMENT_OPTIONS))
employment_label = st.selectbox("Employment type", list(EMPLOYMENT_OPTIONS))
arrangement = ARRANGEMENT_OPTIONS[arrangement_label]
employment = EMPLOYMENT_OPTIONS[employment_label]

if mode == "Search all jobs":
    st.subheader("Search jobs in India")
    query = st.text_input("Job title or keywords", placeholder="e.g. accountant, nurse, software developer, teacher")
    if st.button("Search jobs", type="primary", disabled=not query.strip()):
        with st.spinner("Searching the job index…"):
            jobs, errors = search_jobs(query.strip(), arrangement, employment)
        st.session_state["last_general_query"] = query.strip()
        st.session_state["last_general_jobs"] = jobs
        if errors and not jobs:
            st.error("The public job feed could not be reached: " + errors[0])
        elif not jobs:
            st.info("No listings were returned. Try a broader title or different filters.")
        else:
            st.success(f"Found {len(jobs)} listings from the public job index.")
    if st.session_state.get("last_general_jobs"):
        render_result_controls(
            st.session_state["last_general_jobs"], "general_results"
        )
        board_search_links(st.session_state.get("last_general_query", "jobs"))
else:
    st.subheader("Find jobs that fit a resume")
    resume = st.file_uploader("Upload your resume", type=["pdf", "docx"])
    if resume:
        try:
            resume_text = extract_resume_text(resume)
        except Exception as exc:
            st.error(f"Could not read this resume: {exc}")
            resume_text = ""
        if resume_text.strip():
            detected = find_skills(resume_text)
            st.success("Resume text extracted locally.")
            if groq_is_configured():
                st.caption("Groq receives your selected skills and up to 20 job summaries for matching. Your full resume and contact details are not sent.")
            else:
                st.info("The resume and job descriptions are embedded locally. Groq is optional and is not needed for semantic matching.")
            st.caption("Your full resume stays local. Embeddings are created on this computer; the first search downloads the embedding model once.")
            st.caption("The public feed first returns keyword-based candidates; ChromaDB then ranks those jobs against your local resume embedding.")
            if detected:
                selected_skills = st.multiselect("Skills found (edit these before searching)", detected, default=detected)
            else:
                selected_skills = st.multiselect("Add skills to use for matching", list(SKILL_ALIASES), default=[])
            extra_terms = st.text_input("Optional role or keyword", placeholder="e.g. entry-level, internship, data analyst")
            if st.button("Find resume-matched jobs", type="primary", disabled=not selected_skills and not extra_terms.strip()):
                queries = resume_search_queries(selected_skills)
                if extra_terms.strip():
                    queries.insert(0, extra_terms.strip())
                queries = list(dict.fromkeys(queries))[:5]
                profile_parts = [resume_text]
                if selected_skills:
                    profile_parts.append("User-reviewed skills: " + ", ".join(selected_skills))
                if extra_terms.strip():
                    profile_parts.append("Target role or keyword: " + extra_terms.strip())
                profile_parts.append(f"Preferred location: India. Work arrangement: {arrangement_label}. Employment type: {employment_label}.")

                embedding_error = ""
                resume_embedding = None
                jobs_by_id: dict[str, dict[str, Any]] = {}
                errors = []
                with st.spinner("Embedding your resume locally, searching India listings, and ranking matches…"):
                    try:
                        resume_embedding = embed_resume_profile("\n".join(profile_parts))
                    except Exception as exc:
                        embedding_error = str(exc)

                    for search_query in queries:
                        found, query_errors = search_jobs(search_query, arrangement, employment, limit_per_query=40)
                        errors.extend(query_errors)
                        for job in found:
                            jobs_by_id[job["id"]] = job

                jobs_by_id = {job["id"]: job for job in deduplicate_jobs(list(jobs_by_id.values()))}
                ranked = list(jobs_by_id.values())[:50]
                for job in ranked:
                    job["keyword_score"], job["matched_skills"] = score_job(job, selected_skills)

                if ranked and resume_embedding is not None:
                    try:
                        ranked = semantic_rank_jobs(ranked, resume_embedding)
                    except Exception as exc:
                        embedding_error = str(exc)
                        resume_embedding = None

                if ranked and resume_embedding is None:
                    for job in ranked:
                        job["semantic_score"] = None
                        job["score"] = job["keyword_score"]
                        job["explanation"] = "Local keyword score; semantic embeddings were unavailable."
                    ranked.sort(key=lambda item: (item["score"], item["verified"]), reverse=True)

                groq_error = ""
                if groq_is_configured() and ranked:
                    try:
                        ai_matches = match_jobs_with_groq(ranked[:20], selected_skills)
                        by_id = {str(item["job_id"]): item for item in ai_matches}
                        allowed_skills = set(selected_skills)
                        for job in ranked[:20]:
                            ai_match = by_id.get(str(job["id"]))
                            if ai_match:
                                groq_score = max(0, min(100, int(ai_match["score"])))
                                job["groq_score"] = groq_score
                                if job.get("semantic_score") is not None:
                                    job["score"] = round(
                                        0.50 * job["semantic_score"]
                                        + 0.25 * job["keyword_score"]
                                        + 0.25 * groq_score
                                    )
                                else:
                                    job["score"] = round(0.50 * job["keyword_score"] + 0.50 * groq_score)
                                job["matched_skills"] = [
                                    skill for skill in ai_match.get("matched_skills", [])
                                    if skill in allowed_skills
                                ]
                                job["explanation"] = str(ai_match.get("explanation", ""))[:500]
                        ranked.sort(key=lambda item: (item["score"], item["verified"]), reverse=True)
                    except Exception as exc:
                        groq_error = str(exc)
                st.session_state["last_resume_jobs"] = ranked
                st.session_state["last_resume_queries"] = queries
                st.session_state["last_resume_error"] = groq_error
                st.session_state["last_resume_embedding_error"] = embedding_error
                st.session_state["last_resume_saved"] = save_jobs(ranked) if ranked else 0
                if ranked:
                    st.success(f"Found {len(ranked)} unique listings. Saved {st.session_state['last_resume_saved']} new jobs.")
                elif errors:
                    st.error("No jobs were returned and the feed reported an issue: " + errors[0])
                else:
                    st.info("No listings found for those skills and filters. Try adding a role keyword or broadening the arrangement.")
            if st.session_state.get("last_resume_jobs"):
                if st.session_state.get("last_resume_embedding_error"):
                    st.warning("Semantic embeddings were unavailable; showing local keyword scores instead. " + st.session_state["last_resume_embedding_error"])
                elif st.session_state.get("last_resume_error"):
                    st.warning(f"Groq matching failed; showing semantic and skill scores instead. Details: {st.session_state['last_resume_error']}")
                elif groq_is_configured():
                    st.caption("Final ranking combines semantic similarity, exact skill matches, and Groq's assessment for up to 20 jobs. Scores are ranking signals, not a probability of being hired.")
                else:
                    st.caption("Final ranking combines semantic similarity and exact skill matches. Scores are ranking signals, not a probability of being hired.")
                render_result_controls(
                    st.session_state["last_resume_jobs"],
                    "resume_results",
                    show_match=True,
                )
                board_search_links(extra_terms.strip() or " ".join(selected_skills[:4]))
        else:
            st.warning("No readable text was extracted. If this is a scanned PDF, use a text-based PDF or DOCX.")

st.divider()
with st.expander("Previously saved resume matches"):
    saved = load_saved_jobs()
    if not saved:
        st.write("No jobs have been saved yet.")
    for title, company, url, score, saved_at in saved:
        st.markdown(f"**{title}** — {company} · Match: {score if score is not None else '—'}%")
        if url:
            st.link_button("Open listing", url)
        st.caption(f"Saved: {saved_at}")

st.caption("Public feeds do not include every listing on LinkedIn, Indeed or Naukri. Always confirm work location, eligibility and posting status on the employer/job-board page.")
