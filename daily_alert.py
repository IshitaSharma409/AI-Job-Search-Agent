import html
import re
import smtplib
import sqlite3
import tomllib
from email.message import EmailMessage
from pathlib import Path

import requests
from pypdf import PdfReader
from ai_workflow import MODEL_NAME, run_job_matching
from job_sources import fetch_job_listings


PROJECT_DIR = Path(__file__).resolve().parent
RESUME_PATH = PROJECT_DIR / "resume.pdf"
DATABASE_PATH = PROJECT_DIR / "job_agent.db"
SECRETS_PATH = Path.home() / ".streamlit" / "secrets.toml"

ROLE_TITLE_TERMS = {
    "Data Science Intern": [
        "data science",
        "data scientist",
        "data analyst",
        "data analytics",
        "analytics intern",
        "machine learning intern",
    ],
    "Machine Learning Intern": [
        "machine learning",
        "ml engineer",
        "ai/ml",
        "deep learning",
    ],
    "AI Intern": [
        "ai intern",
        "artificial intelligence",
        "generative ai",
        "machine learning intern",
    ],
    "Junior Data Analyst": [
        "data analyst",
        "data analytics",
        "business intelligence",
        "analytics intern",
    ],
}

GENERIC_SKILLS = {"ai", "git", "github", "docker", "streamlit"}


def read_resume_skills():
    if not RESUME_PATH.exists():
        raise FileNotFoundError(f"Resume not found: {RESUME_PATH}")

    reader = PdfReader(str(RESUME_PATH))
    resume_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]

    heading_pattern = re.compile(
        r"^(?:(?:technical\s+)?skills|core\s+competencies|technologies|"
        r"technical\s+proficiencies|areas\s+of\s+expertise)$",
        re.IGNORECASE,
    )

    start = next(
        (
            index + 1
            for index, line in enumerate(lines)
            if heading_pattern.fullmatch(line.rstrip(":").strip())
        ),
        None,
    )

    if start is None:
        raise ValueError("Could not find a Skills section in resume.pdf.")

    next_sections = {
        "experience", "work experience", "education", "projects",
        "certifications", "summary", "professional summary",
        "internships", "achievements",
    }

    end = len(lines)
    for index in range(start, len(lines)):
        if lines[index].rstrip(":").strip().lower() in next_sections:
            end = index
            break

    section_text = re.sub(r"\s+", " ", " ".join(lines[start:end]))
    section_text = re.sub(r"\s*[‐‑‒–—-]\s*", "-", section_text)

    generic_categories = {
        "languages & libraries",
        "tools & platforms",
        "databases",
        "math & stats",
    }

    skills = []
    seen = set()

    def add_skill(value):
        value = value.strip(" \t\r\n-*")
        if value and value.casefold() not in seen:
            skills.append(value)
            seen.add(value.casefold())

    for section in re.split(r"[●•▪◦]", section_text):
        section = section.strip()
        if not section:
            continue

        if ":" in section:
            category, content = section.split(":", 1)
            category = category.strip()

            if category.casefold() == "machine learning & ai":
                add_skill("Machine Learning")
                add_skill("AI")
            elif category.casefold().startswith("agentic ai"):
                add_skill("Agentic AI")
            elif category.casefold() not in generic_categories:
                add_skill(category)

            section = content

        for part in re.split(r"[,;|]+", section):
            add_skill(part)

    return resume_text, skills


def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def title_matches_role(title, role):
    title = title.casefold()
    return any(term.casefold() in title for term in ROLE_TITLE_TERMS[role])


def calculate_match(job, skills):
    searchable_text = " ".join(
        [
            job.get("title", ""),
            job.get("excerpt", ""),
            clean_html(job.get("description", "")),
        ]
    ).casefold()

    scored_skills = [
        skill for skill in skills
        if skill.casefold() not in GENERIC_SKILLS
    ]

    matched_skills = []
    for skill in scored_skills:
        pattern = rf"(?<!\w){re.escape(skill.casefold())}(?!\w)"
        if re.search(pattern, searchable_text):
            matched_skills.append(skill)

    score = (
        round(100 * len(matched_skills) / len(scored_skills))
        if scored_skills
        else 0
    )
    return score, matched_skills, len(scored_skills)


def initialize_database():
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                company TEXT,
                link TEXT,
                match_score INTEGER,
                matched_skills TEXT,
                saved_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_new_jobs(ranked_jobs):
    new_jobs = []

    with sqlite3.connect(DATABASE_PATH) as connection:
        for score, matched_skills, skill_count, job in ranked_jobs:
            job_id = job.get("guid") or job.get("applicationLink")
            if not job_id:
                continue

            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO jobs
                    (job_id, title, company, link, match_score, matched_skills)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(job_id),
                    job.get("title", "Untitled job"),
                    job.get("companyName", "Not listed"),
                    job.get("applicationLink", ""),
                    score,
                    ", ".join(matched_skills),
                ),
            )

            if cursor.rowcount:
                new_jobs.append((score, matched_skills, skill_count, job))

    return new_jobs


def send_email(new_jobs):
    with SECRETS_PATH.open("rb") as secrets_file:
        secrets = tomllib.load(secrets_file)

    settings = secrets["smtp"]
    message = EmailMessage()
    message["Subject"] = f"{len(new_jobs)} new job match(es) found"
    message["From"] = settings["sender"]
    message["To"] = settings["recipient"]

    lines = ["New jobs matching your resume:\n"]

    for score, matched_skills, _skill_count, job in new_jobs:
        lines.extend(
            [
                f"Role: {job.get('title', 'Untitled job')}",
                f"Company: {job.get('companyName', 'Not listed')}",
                f"Match: {score}%",
                f"Matching skills: {', '.join(matched_skills) or 'None listed'}",
                f"Apply: {job.get('applicationLink', '')}",
                "",
            ]
        )

    message.set_content("\n".join(lines))

    with smtplib.SMTP(settings["server"], int(settings["port"])) as server:
        server.starttls()
        server.login(
            settings["sender"],
            settings["app_password"].replace(" ", ""),
        )
        server.send_message(message)


def main():
    if not SECRETS_PATH.exists():
        raise FileNotFoundError(f"Email settings not found: {SECRETS_PATH}")

    resume_text, skills = read_resume_skills()
    initialize_database()
    search_terms = []
    for skill in skills:
        normalized = skill.strip()
        if (
            normalized.casefold() not in GENERIC_SKILLS
            and len(normalized) <= 30
            and not any(character in normalized for character in "&/()")
        ):
            search_terms.append(normalized)
        if len(search_terms) >= 5:
            break

    if not search_terms:
        search_terms = ["data science", "machine learning"]

    jobs, source_errors = fetch_job_listings(search_terms)
    for source_error in source_errors:
        print(f"Source notice: {source_error}")

    candidates = []
    for job in jobs:
        searchable = " ".join(
            [
                job.get("title", ""),
                job.get("excerpt", ""),
                clean_html(job.get("description", "")),
            ]
        ).casefold()
        if any(term.casefold() in searchable for term in search_terms):
            candidates.append(job)

    def india_first(job):
        restrictions = job.get("locationRestrictions")
        if isinstance(restrictions, list):
            if any(
                isinstance(item, dict)
                and (
                    str(item.get("alpha2", "")).upper() == "IN"
                    or "india" in str(item.get("name", "")).casefold()
                )
                for item in restrictions
            ):
                return 1
            if not restrictions and job.get("sourceName") == "Himalayas":
                return 1
        return int("india" in str(job.get("location", "")).casefold())

    candidates.sort(key=lambda job: (india_first(job), job.get("pubDate", 0)), reverse=True)
    candidates = candidates[:30]

    if not candidates:
        print("No resume-related listings found in the available feeds.")
        return

    ai_results = run_job_matching(
        resume_text=resume_text,
        user_skills=skills,
        role="Recommend suitable roles based on the uploaded resume",
        jobs=candidates,
    )["ranked_jobs"]

    ai_results.sort(
        key=lambda item: (india_first(item["job"]), item["score"]),
        reverse=True,
    )

    ranked_jobs = [
        (item["score"], item["matched_skills"], len(skills), item["job"])
        for item in ai_results
    ]

    ranked_jobs.sort(key=lambda item: item[0], reverse=True)
    new_jobs = save_new_jobs(ranked_jobs)

    print(f"Found {len(ranked_jobs)} AI-assessed listings using {MODEL_NAME}.")
    print(f"Saved {len(new_jobs)} new listings.")

    if new_jobs:
        send_email(new_jobs)
        print(f"Emailed {len(new_jobs)} new job(s).")
    else:
        print("No new jobs to email.")


if __name__ == "__main__":
    main()
