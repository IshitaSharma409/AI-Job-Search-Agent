# AI Job Search Agent

> **An AI-powered, multi-source job discovery, explainable resume-matching, and application tracking platform.**

[![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.14-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.0-646CFF.svg)](https://vitejs.dev/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-38B2AC.svg)](https://tailwindcss.com/)
[![Tests](https://img.shields.io/badge/Tests-26%20Passed-brightgreen.svg)]()
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)]()

---

## 1. Problem Statement

Modern job hunting is fragmented, tedious, and opaque:
- **Dispersed Vacancies:** Job seekers waste countless hours manually jumping between disparate job portals (Himalayas, Adzuna, The Muse, remote aggregators, company boards), repeatedly entering the same search filters.
- **Duplicate & Stale Postings:** Aggregator boards cross-post listings under subtly different titles and URLs, creating confusion and wasted applications.
- **Black-Box ATS Algorithms:** Proprietary Applicant Tracking Systems silently reject qualified candidates without transparent feedback on missing qualifications or skill gaps.
- **Unreliable "AI" Tools:** Generic AI extensions frequently hallucinate applicant qualifications, generate misleading summaries, or unlawfully scrape protected platforms (such as LinkedIn or Indeed), violating terms of service.

### The Solution: AI Job Search Agent
The **AI Job Search Agent** provides a transparent, developer-friendly, and grounded alternative. It ingests candidate resumes (PDF/DOCX), normalizes extracted skills against a canonical taxonomy, aggregates vacancies across authorized public feeds and existing databases with cryptographic SHA-256 deduplication, scores candidate fit across 5 mathematically grounded factors, and tracks job applications through a complete 5-stage lifecycle.

---

## 2. System Architecture

The application is structured as a **modular monolith** with clean separation of concerns:

```mermaid
graph TD
    User([Job Seeker / Browser]) <-->|Vite + React SPA :5173| Frontend[Frontend React SPA]
    Frontend <-->|REST API + CORS :8000| Backend[FastAPI Backend Core]
    
    subgraph Backend Services
        Router[API Routers: resumes, profiles, jobs, applications]
        ResumeParser[Resume Parser: PyMuPDF / docx]
        SkillNormalizer[Skill Normalizer & Canonical Taxonomy]
        Matcher[Job Matcher: 5-Factor Grounded Scoring]
        CollectorBridge[Existing Collector Bridge: job_agent.db & feeds]
    end

    Router --> ResumeParser
    Router --> SkillNormalizer
    Router --> Matcher
    Router --> CollectorBridge

    subgraph Data Stores
        PG[(PostgreSQL / SQLite Storage)]
        PrivateUploads[(Secure private_uploads/)]
        LegacyDB[(Legacy job_agent.db : 218 Saved Jobs)]
    end

    Router <--> PG
    ResumeParser --> PrivateUploads
    CollectorBridge <-->|Read-Only URI Query| LegacyDB
    CollectorBridge <-->|External Feeds| JobAPIs[Remote Job Feeds: Himalayas, Adzuna, Muse]
```

### Architectural Highlights:
- **Frontend Presentation Layer (`frontend/`):** React 18 SPA built with Vite and Tailwind CSS. Provides interactive resume uploads, profile corrections, multi-criteria job filtering, score visualizations, and an application pipeline.
- **FastAPI Core & Routers (`backend/app/api/routers/`):** Async ASGI API with automated OpenAPI/Swagger documentation, Pydantic v2 data validation, CORS protection, and standardized HTTP error envelopes.
- **Resume Ingestion Engine (`backend/app/services/resume_parser.py`):** Multi-backend text extractor supporting binary PDF (PyMuPDF `fitz` with `pypdf` fallback) and DOCX (`python-docx`).
- **Canonical Skill Taxonomy (`backend/app/services/skill_extractor.py`):** Aliasing dictionary that normalizes variations (e.g., `k8s` → `Kubernetes`, `node` → `Node.js`, `postgres` → `PostgreSQL`) to prevent false-negative skill mismatches.
- **5-Factor Grounded Job Matcher (`backend/app/services/job_matcher.py`):** Transparent scoring algorithm generating evidence-based explanations without LLM hallucination.
- **Existing Job Collector Bridge (`backend/app/job_sources/existing_collector.py`):** Integrates the user's legacy job collector (`job_agent.db` with 218 saved jobs) via URI read-only queries and push webhooks.

---

## 3. Key Features

- **Multi-Source Job Aggregation:** Connects to authorized external job feeds (Himalayas, The Muse, Adzuna) and local historical databases into a unified Pydantic job schema.
- **Cryptographic SHA-256 Deduplication:** Generates unique hash keys from canonical `title + company + location` tuples, eliminating duplicate listings across multiple feeds.
- **Grounded 5-Factor Match Scoring:** Eliminates black-box scoring by evaluating candidates across five explicit criteria:
  $$\text{Match Score} = 0.35 \times \text{Skills} + 0.30 \times \text{Semantic Fit} + 0.15 \times \text{Experience} + 0.10 \times \text{Education} + 0.10 \times \text{Preferences}$$
- **Evidence-Based Match Explanations:** Every match rationale cites explicit evidence: matched skills, missing skills, and experience alignment. No hallucinated requirements.
- **Interactive Profile Correction:** Users can review and edit extracted profile details, ensuring parsing quirks never skew job recommendations.
- **Application Lifecycle Pipeline:** Built-in tracker managing application transitions (`SAVED` → `APPLIED` → `INTERVIEWING` → `OFFER` → `REJECTED`).
- **Zero-Downtime Database Resilience:** Supports production PostgreSQL with pure-Python `pg8000` driver, automatically falling back to local SQLite for instant local development.
- **Strict Privacy & Anti-Scraping Compliance:** Respects platform terms of service: no unauthorized scraping of LinkedIn, Indeed, or Naukri.

---

## 4. Technology Stack & Design Decisions

| Layer / Component | Technology | Why This Technology Was Chosen |
| :--- | :--- | :--- |
| **Backend Framework** | **FastAPI 0.115+** | High performance async I/O, native Pydantic v2 validation, self-documenting OpenAPI/Swagger schemas. |
| **ASGI Web Server** | **Uvicorn** | Lightning-fast ASGI server for production and local development. |
| **Document Parsing** | **PyMuPDF (`fitz`) & python-docx** | Robust, C-accelerated binary PDF text and metadata extraction with fallback to `pypdf`. |
| **Database & ORM** | **SQLAlchemy 2.0 & pg8000** | Modern SQLAlchemy 2.0 ORM paired with `pg8000`, a 100% pure-Python PostgreSQL driver compatible with Windows 11 Smart App Control policies without native C/Cython DLL compilation blocks. |
| **Local DB Fallback** | **SQLite 3** | Built-in zero-dependency database allowing out-of-the-box local testing without running a PostgreSQL service. |
| **Frontend Framework** | **React 18 + Vite** | Fast Hot Module Replacement (HMR), component-driven UI architecture for responsive search and state management. |
| **Styling & UI** | **Tailwind CSS + Lucide Icons** | Utility-first, clean modern styling with responsive design tokens. |
| **AI Inference** | **Groq API (`openai/gpt-oss-20b`)** | Ultra-low latency LLM inference for candidate profile analysis and workflow execution. |
| **Automated Testing** | **Pytest** | Comprehensive test runner verifying quality, foundation APIs, and complete end-to-end user journeys (26 automated tests). |

---

## 5. Folder Structure

```text
AI_Job_Search_Agent/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routers/
│   │   │       ├── applications.py   # Application pipeline endpoints
│   │   │       ├── jobs.py           # Multi-source search, match & sync
│   │   │       ├── profiles.py       # Candidate profile review & edit
│   │   │       └── resumes.py        # Resume upload & parsing
│   │   ├── core/
│   │   │   └── config.py             # Pydantic v2 application settings
│   │   ├── database/
│   │   │   ├── connection.py         # Resilient DB connection engine
│   │   │   └── models.py             # SQLAlchemy 2.0 ORM schemas
│   │   ├── job_sources/
│   │   │   ├── base.py               # Abstract job connector base class
│   │   │   └── existing_collector.py # Legacy job_agent.db & feed bridge
│   │   ├── schemas/
│   │   │   └── common.py             # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── job_matcher.py        # Multi-factor grounded match scoring
│   │   │   ├── resume_parser.py      # PDF / DOCX ingestion engine
│   │   │   └── skill_extractor.py    # Canonical skill taxonomy normalizer
│   │   └── main.py                   # FastAPI ASGI entrypoint & CORS config
│   └── requirements.txt              # Pinned backend dependencies
├── docs/                             # Design & Architecture specifications
│   ├── current_project_review.md
│   ├── requirements.md
│   ├── screen_design.md
│   ├── api_design.md
│   ├── database_design.md
│   └── architecture.md
├── frontend/                         # Vite + React single-page app
│   ├── src/
│   │   ├── services/api.js           # Centralized Axios API client
│   │   ├── App.jsx                   # Main React component
│   │   ├── index.css                 # Tailwind CSS styles
│   │   └── main.jsx                  # React DOM root
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
├── tests/                            # Automated test suites (26 tests)
│   ├── test_backend_foundation.py    # Router, health & CORS tests
│   ├── test_full_user_journey_audit.py # End-to-end user journey tests
│   └── test_phase2_quality.py        # Environment & structure checks
├── .env.example                      # Template environment variables
├── .gitignore                        # Strict Git exclusion rules
├── app.py                            # Legacy Streamlit prototype (preserved)
├── daily_alert.py                    # Legacy email alert script (preserved)
├── job_sources.py                    # Legacy scrapers/connectors (preserved)
├── job_agent.db                      # Legacy SQLite database (218 saved jobs)
└── README.md                         # Project documentation
```

---

## 6. Installation & Setup Instructions (Windows PowerShell)

### Prerequisites
1. **Python:** Python 3.12 or 3.14 installed.
2. **Git:** Git for Windows installed.
3. **Node.js:** Node.js v18+ LTS (`winget install OpenJS.NodeJS.LTS`).

---

### Step 1: Clone or Open Project
Open PowerShell and navigate to the project directory:
```powershell
cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent
```

---

### Step 2: Set Up Python Virtual Environment
Activate the project's virtual environment:
```powershell
.\.venv314\Scripts\Activate.ps1
```
*(If creating a new virtual environment from scratch: `python -m venv .venv; .\.venv\Scripts\Activate.ps1`)*

Install dependencies using pure-Python wheels:
```powershell
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

---

### Step 3: Configure Environment Variables
Copy `.env.example` to create your local `.env`:
```powershell
Copy-Item .env.example .env
```

Verify or update the configuration in `.env`:
| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `APP_ENV` | Application environment | `development` |
| `APP_NAME` | Name of the application | `AI Job Search Agent` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+pg8000://postgres:postgres@localhost:5432/job_agent` |
| `SECRET_KEY` | Application secret key | Min 32 random characters |
| `FRONTEND_ORIGIN`| Allowed CORS origin | `http://localhost:5173` |
| `GROQ_API_KEY` | Groq API authentication key | `gsk_...` |
| `GROQ_MODEL` | Default LLM model | `openai/gpt-oss-20b` |
| `UPLOAD_DIRECTORY`| Path for uploaded resumes | `private_uploads` |
| `MAX_UPLOAD_SIZE_MB`| Max allowed resume file size | `10` |

> **Note on Database:** If PostgreSQL is not running locally, the application automatically uses `sqlite:///database.db` so you can test and run immediately without configuring a database server!

---

### Step 4: Set Up Frontend (Node.js)
In a second PowerShell window, install frontend packages:
```powershell
cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent\frontend
npm install
```

---

## 7. Running the Application

### Start the FastAPI Backend (Terminal 1)
```powershell
cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent
.\.venv314\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Backend API Base:** `http://localhost:8000`
- **Interactive Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Check Endpoint:** [http://localhost:8000/health](http://localhost:8000/health)

### Start the React Frontend (Terminal 2)
```powershell
cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent\frontend
npm run dev
```
- **Frontend Web UI:** [http://localhost:5173](http://localhost:5173)

---

## 8. REST API Reference

| HTTP Method | Route | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Root service welcome and status | `200 OK` |
| `GET` | `/health` | System health check and uptime | `200 OK` |
| `GET` | `/api/v1/health` | Scoped API v1 health endpoint | `200 OK` |
| `POST` | `/api/v1/resumes/upload` | Upload & parse resume (`.pdf`, `.docx`) | `201 Created` |
| `GET` | `/api/v1/resumes/` | List uploaded resumes for candidate | `200 OK` |
| `GET` | `/api/v1/profiles/current` | Retrieve candidate profile and skills | `200 OK` |
| `PUT` | `/api/v1/profiles/current` | Update candidate profile & skills | `200 OK` |
| `POST` | `/api/v1/jobs/search` | Search & rank jobs from multiple sources | `200 OK` |
| `GET` | `/api/v1/jobs/saved` | Retrieve saved jobs (from DB & legacy SQLite)| `200 OK` |
| `POST` | `/api/v1/jobs/sync/existing` | Pull jobs from legacy `job_agent.db` | `200 OK` |
| `POST` | `/api/v1/jobs/import/existing` | Webhook to push external jobs into agent | `201 Created` |
| `GET` | `/api/v1/applications/` | List candidate job applications | `200 OK` |
| `POST` | `/api/v1/applications/` | Create a new job application | `201 Created` |
| `PATCH`| `/api/v1/applications/{id}`| Update application pipeline status | `200 OK` |

---

## 9. Automated Testing Guide

The project includes 26 automated unit and end-to-end integration tests:
- **`tests/test_phase2_quality.py` (8 tests):** Verifies Python environment, `.env` file safety, `.gitignore` rules, backend dependencies, SQLite preservation, frontend files, package.json validity, and git status.
- **`tests/test_backend_foundation.py` (8 tests):** Tests root endpoint, health check endpoints, OpenAPI schema, CORS preflight headers, and all router endpoints.
- **`tests/test_full_user_journey_audit.py` (10 tests):** Executes the entire 15-step end-to-end user journey:
  1. Service health and welcome check
  2. Binary resume upload and parsing (`resume.pdf`)
  3. Upload validation (rejection of malicious/invalid file extensions)
  4. Candidate profile review and correction
  5. Multi-source job search and legacy integration
  6. Cryptographic SHA-256 deduplication integrity
  7. Accessing historical saved jobs from `job_agent.db` (218 listings)
  8. Application tracking pipeline state transitions
  9. Collector synchronization and push webhooks
  10. Security headers and CORS origins

### Run All Tests
Execute pytest via the signed Python executable:
```powershell
python -m pytest tests/ -v
```

Expected output:
```text
====================== 26 passed, 14 warnings in 21.93s =======================
```

---

## 10. Screenshots & Demonstration Guide

### Capturing Portfolio Screenshots
When taking screenshots to showcase this project in your portfolio, capture:
1. **Interactive Swagger API (`http://localhost:8000/docs`):** Shows all documented endpoints, request bodies, and models.
2. **React Dashboard (`http://localhost:5173`):** Demonstrates real-time backend connection status and clean modern layout.
3. **Resume Parsing & Skill Extraction:** Visualizes candidate details and canonical skill chips extracted from `resume.pdf`.
4. **Explainable Match Scoring Card:** Displays the 5-factor breakdown (Skills 35%, Semantic 30%, Experience 15%, etc.) with matched vs. missing skills.
5. **Application Kanban Pipeline:** Shows application cards progressing across `SAVED`, `APPLIED`, `INTERVIEWING`, and `OFFER`.

### 5-Minute Portfolio Presentation Script
1. **Introduction (1 min):** Explain the problem of fragmented job boards and opaque ATS algorithms. Introduce the AI Job Search Agent as a grounded, transparent alternative.
2. **Architecture Walkthrough (1 min):** Present the Mermaid diagram showing FastAPI, React, PostgreSQL/SQLite, PyMuPDF, and the legacy data bridge.
3. **Live Demonstration (2 min):**
   - Upload a sample PDF resume to `POST /api/v1/resumes/upload`.
   - Show normalized skill extraction and review in `GET /api/v1/profiles/current`.
   - Run a multi-source job search: demonstrate SHA-256 deduplication and grounded 5-factor scoring.
   - Transition an application from `SAVED` to `APPLIED` via `PATCH /api/v1/applications/{id}`.
4. **Code Quality & Testing (1 min):** Run `python -m pytest tests/ -v` showing all 26 automated tests passing in seconds.

---

## 11. Security, Privacy & Compliance

- **No Scraping Violations:** Does not scrape LinkedIn, Indeed, or Naukri. Utilizes legitimate public feeds, APIs, and user-provided databases.
- **Zero Committed Secrets:** `.gitignore` excludes `.env`, `.streamlit/secrets.toml`, API keys, and local SQLite databases (`*.db`).
- **File Upload Protection:** Validates file magic bytes and extensions, enforces a 10MB limit, and stores uploaded files outside the public web root in `private_uploads/`.
- **CORS Protection:** Configured with explicit origins (`http://localhost:5173`) rather than wildcard permissions.
- **Read-Only Database Access:** Connects to legacy databases via read-only URI mode (`file:job_agent.db?mode=ro`) to prevent data corruption.

---

## 12. GitHub Repository Presentation

### Repository Header Tagline
> **AI Job Search Agent:** Multi-source job aggregation, explainable resume matching, and application tracking built with FastAPI, React, PostgreSQL, and LangGraph.

### Suggested GitHub Topics / Tags
`fastapi` &middot; `react` &middot; `python` &middot; `vite` &middot; `tailwind-css` &middot; `job-search` &middot; `resume-parser` &middot; `ai-agent` &middot; `langchain` &middot; `langgraph` &middot; `postgresql` &middot; `pymupdf` &middot; `portfolio-project`

---

## 13. Future Roadmap

- [ ] **Docker Compose Stack:** Add `docker-compose.yml` orchestrating FastAPI, React, and PostgreSQL + pgvector into a one-command deployment.
- [ ] **Asynchronous Task Queue:** Integrate Celery and Redis to handle batch PDF parsing and multi-feed aggregation in the background.
- [ ] **Vector Similarity Search:** Implement pgvector storage with `sentence-transformers/all-MiniLM-L6-v2` for dense semantic resume-to-job matching.
- [ ] **OAuth2 Candidate Authentication:** Multi-user JWT authentication allowing candidates to manage private profiles and applications.

---

## 14. License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
