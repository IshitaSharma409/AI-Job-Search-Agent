# Current Project Review & Asset Inventory (Phase 0 Audit)

**Date:** 2026-11-20  
**Project:** AI Job Search Agent  
**Location:** `c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent`

---

## 1. What Already Works

1. **Streamlit UI Prototype (`app.py`):**
   - Web application with dual modes: "Search all jobs" and "Find jobs from my resume".
   - Filters for Work Arrangement (Remote, Hybrid, On-site) and Employment Type (Full-time, Part-time, Contract, Internship, Temporary).
   - Dynamic results controls: source filter, layout toggle (Compact vs. Detailed), page count selector.
   - External links to LinkedIn, Indeed India, and Naukri with pre-filled search queries.

2. **Resume Text Extraction (`app.py`, `daily_alert.py`):**
   - In-memory parsing for `.pdf` (via `pypdf.PdfReader`) and `.docx` (via `docx.Document`).
   - Text extraction across normal paragraphs and embedded table cells.

3. **Rule-Based Skill Extraction (`app.py`):**
   - Text normalization handling soft hyphens (`\u00ad`) and Unicode dashes.
   - Pattern matching against `SKILL_ALIASES` covering 45+ technical skills and aliases (e.g., Python, SQL, Machine Learning, Deep Learning, Generative AI, LangChain, LangGraph, Docker, etc.).
   - Skill-to-search query mapping via `SKILL_SEARCH_GROUPS`.

4. **Semantic Retrieval & Embeddings (`semantic_matching.py`):**
   - Sentence-Transformers model: `sentence-transformers/all-MiniLM-L6-v2`.
   - Local disk-backed vector storage with ChromaDB (`.job_vectors/chroma.sqlite3`).
   - Long-text chunking (100 words/chunk), average vector aggregation, and cosine distance queries.
   - Batch isolation via UUID tagging and cleanup of stale batches.

5. **LLM Evaluation & LangGraph (`groq_matching.py`, `ai_workflow.py`):**
   - `groq_matching.py`: Uses `ChatGroq` (`openai/gpt-oss-20b`) with strict Pydantic JSON schema output (`JobFitBatch`). Structured output contains `job_id`, `score`, `matched_skills`, and single-sentence `explanation`.
   - `ai_workflow.py`: Two-node LangGraph graph (`extract_resume_profile` -> `assess_job_fit`) configured for Ollama (`qwen3:4b`).

6. **Job Feed Connectors (`job_sources.py`):**
   - Working HTTP clients for Himalayas (remote listings), The Muse (location-based listings), and Arbeitnow (public API).
   - In `app.py`: Peopleseek public API integration (`https://jobs.peopleseek.ai/api/v1/jobs`) with query deduplication.

7. **Local SQLite Persistence (`job_agent.db`):**
   - `saved_jobs`: 218 previously saved job listings with `job_id`, `title`, `company`, `url`, `match_score`, and `saved_at`.
   - `jobs`: 4 legacy scraped listings.

---

## 2. What Is Incomplete & What Cannot Scale

1. **Architecture Monolith:**
   - The entire frontend, data access, network calls, and AI logic are bundled into Streamlit.
   - No REST API exists to allow mobile apps, independent React web clients, or third-party agent integration.
2. **Missing PostgreSQL Database:**
   - SQLite lacks concurrency for multiple concurrent users and cannot efficiently execute pgvector operations inside transactional relational queries.
3. **Missing Decoupled React Frontend:**
   - Streamlit re-executes Python scripts on every interaction, causing slow page reloads and state management limitations.
   - A dedicated React (Vite + Tailwind CSS) client is needed for modern UX (profile editing, drag-and-drop resume upload, responsive dashboard).
4. **Resume Parsing Depth:**
   - Currently uses `pypdf` which often drops complex column layouts; needs `PyMuPDF` (`fitz`) and structured Pydantic extraction for education, projects, and work history.
5. **Job Deduplication & Normalization:**
   - Deduplication in `app.py` is memory-only for the active search session. There is no persistent content hashing or URL canonicalization across searches.
6. **Scoring Rigor:**
   - Scores currently rely on ad-hoc weighting without explicit separation between hard requirements (experience, location) and soft similarity.

---

## 3. Code That Can Be Reused

The following tested logic will be ported directly into the new modular FastAPI services:

| Existing Code | Destination in New Architecture | Purpose |
| :--- | :--- | :--- |
| `SKILL_ALIASES` in `app.py` | `backend/app/services/skill_extractor.py` | Canonical skill normalization and synonym matching. |
| `semantic_matching.py` | `backend/app/ml/embeddings.py` | Model loading, chunking, and vector similarity calculations. |
| `groq_matching.py` prompt & schema | `backend/app/services/job_matcher.py` & `agents/` | Grounded match explanations without hallucinations. |
| `job_sources.py` normalizers | `backend/app/job_sources/` | Mapping provider feeds (Himalayas, Arbeitnow, Muse) to the common job schema. |
| Existing 218 saved jobs | Migration script / Seed data | Preserving the user's previously saved jobs in the new PostgreSQL database. |

---

## 4. Code That Should Be Redesigned

1. **`app.py` UI:** Streamlit interface will remain intact as a reference/fallback, but primary UX will be rebuilt in React.
2. **Database Schema:** Replace the 2 flat SQLite tables with a normalized PostgreSQL schema (`users`, `resumes`, `candidate_profiles`, `candidate_skills`, `job_sources`, `jobs`, `job_matches`, `saved_jobs`, `applications`).
3. **Connector Layer:** Encapsulate procedural functions (`fetch_job_listings`) into an object-oriented `BaseJobConnector` class with uniform error handling, retries, and pagination.

---

## 5. Required API Keys & Provider Accounts

1. **Groq API Key:**
   - Currently configured in `.streamlit/secrets.toml`.
   - Required for fast, structured LLM extraction and grounded match explanations.
2. **The Muse API Key (Optional):**
   - Free registration needed for high-volume requests to The Muse job board.
3. **Adzuna App ID & App Key (Planned in Phase 9):**
   - Free developer account at `developer.adzuna.com` providing approved API access for India and international listings.

---

## 6. Sensitive Files & Security Measures

| Sensitive Asset | Location | Security Rule |
| :--- | :--- | :--- |
| Groq API Key | `.streamlit/secrets.toml` | Never commit to Git; move to root `.env` ignored by Git. |
| User Resume | `resume.pdf` | Contains private contact info; must be excluded from Git commits. |
| Vector Index | `.job_vectors/` | Binary embeddings; exclude from Git tracking. |
| SQLite Database | `job_agent.db` | Contains user data; preserve locally, do not commit. |
| Virtual Environments | `.venv*` | Exclude from Git tracking. |
