# AI Job Search Agent

An AI-powered, multi-source job discovery, explainable resume matching, and application tracking platform.

---

## 1. System Architecture

The AI Job Search Agent is designed as a modular monolith adhering to clean architecture principles:

```mermaid
graph TD
    User([Job Seeker / Browser]) <-->|Vite + React UI :5173| Frontend[Frontend React SPA]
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

### Key Subsystems:
1. **Frontend Presentation Layer (`frontend/`):** React 18, Vite, and Tailwind CSS delivering candidate profile management, search filtering, match scoring visualizations, and an application Kanban pipeline.
2. **API Routing & Middleware (`backend/app/api/routers/`):** Modular FastAPI routers with CORS protection, request validation via Pydantic v2 schemas, and standard HTTP error envelopes.
3. **Resume Ingestion & Parsing (`backend/app/services/resume_parser.py`):** Multi-backend text extractor supporting PDF (PyMuPDF/fitz with pypdf fallback) and DOCX (python-docx), strictly validating file extensions and payload sizes.
4. **Skill Taxonomy & Normalization (`backend/app/services/skill_extractor.py`):** Canonical skill aliasing and fuzzy normalization ensuring consistent matching across heterogeneous job listings and candidate resumes.
5. **Grounded Job Matcher (`backend/app/services/job_matcher.py`):** Transparent, multi-factor scoring formula (Skills 35%, Semantic 30%, Experience 15%, Education 10%, Preferences 10%) producing non-hallucinated, evidence-based match rationales.
6. **Existing Job Collector Integration (`backend/app/job_sources/existing_collector.py`):** Secure bridge connecting the legacy `job_agent.db` (218 saved jobs) and live feeds (`daily_alert.py`, `job_sources.py`) via URI read-only queries, cryptographic SHA-256 deduplication, and bi-directional synchronization.

---

## 2. Key Features

- **Multi-Source Job Aggregation:** Ingests jobs across multiple feeds and queries existing local databases into a unified schema.
- **SHA-256 Deduplication:** Prevents duplicate listings across feeds using canonical `title + company + location` cryptographic hashing.
- **Explainable AI Matching:** Generates grounded match summaries and identifies matched skills, missing skills, and experience alignment without hallucinating data.
- **Interactive Profile Editing:** Allows users to review, correct, and augment extracted skills and preferences to prevent extraction errors from skewing recommendations.
- **Application Tracking Pipeline:** Built-in tracker managing application status transitions (`SAVED` -> `APPLIED` -> `INTERVIEWING` -> `OFFER` -> `REJECTED`).
- **Resilient Database Layer:** Supports production PostgreSQL with pure-Python `pg8000` driver, with seamless fallback to SQLite for zero-configuration local development.

---

## 3. Technology Stack

- **Backend Framework:** FastAPI 0.115+, Pydantic v2, Starlette, Uvicorn
- **Python Version:** Python 3.12 / 3.14 (Pure-Python wheels verified for Windows 11 Smart App Control)
- **Database & ORM:** SQLAlchemy 2.0 (pure-python), `pg8000` (PostgreSQL driver), SQLite 3
- **Document Processing:** PyMuPDF (`fitz`), `pypdf`, `python-docx`
- **Frontend Framework:** React 18, Vite, Tailwind CSS, Lucide React, Axios
- **AI & LLM Services:** Groq API (`openai/gpt-oss-20b`), LangChain, LangGraph
- **Testing:** Pytest (26 automated test suites covering backend foundations, quality, and complete end-to-end user journeys)

---

## 4. Folder Structure

```text
AI_Job_Search_Agent/
├── backend/
│   └── app/
│       ├── api/
│       │   └── routers/
│       │       ├── applications.py   # Application tracking endpoints
│       │       ├── jobs.py           # Multi-source search, match & sync
│       │       ├── profiles.py       # Candidate profile review & edit
│       │       └── resumes.py        # Resume upload & parsing
│       ├── core/
│       │   └── config.py             # Pydantic v2 application settings
│       ├── database/
│       │   ├── connection.py         # Resilient DB connection engine
│       │   └── models.py             # SQLAlchemy 2.0 ORM schemas
│       ├── job_sources/
│       │   ├── base.py               # Abstract job connector base class
│       │   └── existing_collector.py # Legacy job_agent.db & feed bridge
│       ├── schemas/
│       │   └── common.py             # Pydantic request/response schemas
│       ├── services/
│       │   ├── job_matcher.py        # Multi-factor grounded match scoring
│       │   ├── resume_parser.py      # PDF / DOCX ingestion engine
│       │   └── skill_extractor.py    # Canonical skill taxonomy normalizer
│       └── main.py                   # FastAPI ASGI entrypoint & CORS config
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
├── .gitignore                        # Git exclusion rules
├── app.py                            # Legacy Streamlit prototype (preserved)
├── daily_alert.py                    # Legacy email alert script (preserved)
├── job_sources.py                    # Legacy scrapers/connectors (preserved)
├── job_agent.db                      # Legacy SQLite database (218 saved jobs)
└── README.md                         # Project documentation
```

---

## 5. Setup and Execution Instructions (Windows PowerShell)

### Prerequisites
1. **Python:** Python 3.12 or 3.14 installed.
2. **Git:** Git for Windows installed.
3. **Node.js:** Node.js v18+ LTS (`winget install OpenJS.NodeJS.LTS`).

### 1. Backend Setup
Open PowerShell and navigate to the project root:
```powershell
cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent
```

Activate the virtual environment:
```powershell
.\.venv314\Scripts\Activate.ps1
```

Copy `.env.example` to `.env` and verify your configuration:
```powershell
Copy-Item .env.example .env
```

Ensure your Groq API key is set in `.env`:
```text
GROQ_API_KEY=gsk_...
GROQ_MODEL=openai/gpt-oss-20b
```

### 2. Frontend Setup
Navigate to the frontend folder and install dependencies:
```powershell
cd frontend
npm install
cd ..
```

---

## 6. Running the Application

### Start the Backend Server
Run the FastAPI application via Python module execution:
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Base URL: `http://localhost:8000`
- Interactive Swagger UI: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### Start the Frontend Server
In a separate PowerShell terminal window:
```powershell
cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent\frontend
npm run dev
```
- Frontend UI: `http://localhost:5173`

---

## 7. REST API Documentation

| Method | Endpoint | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Root welcome and status message | `200 OK` |
| `GET` | `/health` | Service health status and timestamp | `200 OK` |
| `GET` | `/api/v1/health` | API v1 scoped health status | `200 OK` |
| `POST` | `/api/v1/resumes/upload` | Upload and parse resume (`.pdf`, `.docx`) | `201 Created` |
| `GET` | `/api/v1/resumes/` | List uploaded resumes for candidate | `200 OK` |
| `GET` | `/api/v1/profiles/current` | Retrieve candidate profile and skills | `200 OK` |
| `PUT` | `/api/v1/profiles/current` | Update candidate profile & skills | `200 OK` |
| `POST` | `/api/v1/jobs/search` | Search & rank jobs from multiple sources | `200 OK` |
| `GET` | `/api/v1/jobs/saved` | Retrieve saved jobs (from DB & legacy SQLite)| `200 OK` |
| `POST` | `/api/v1/jobs/sync/existing` | Pull jobs from legacy `job_agent.db` | `200 OK` |
| `POST` | `/api/v1/jobs/import/existing` | Push webhook to import external jobs | `201 Created` |
| `GET` | `/api/v1/applications/` | List candidate job applications | `200 OK` |
| `POST` | `/api/v1/applications/` | Create a new job application | `201 Created` |
| `PATCH`| `/api/v1/applications/{id}`| Update application pipeline status | `200 OK` |

---

## 8. Automated Testing Guide

The application includes a comprehensive test suite of 26 tests across 3 modules:
- `tests/test_phase2_quality.py`: Validates environment, Python version, git hygiene, and dependency health.
- `tests/test_backend_foundation.py`: Validates CORS preflight headers, OpenAPI docs, and router definitions.
- `tests/test_full_user_journey_audit.py`: Validates the complete 15-step end-to-end user journey (uploading real PDF, parsing, rejecting invalid files, profile review/edit, multi-source search, deduplication, match scoring, SQLite saved jobs access, application pipeline transitions, webhook sync, and security headers).

### Run the Entire Test Suite
Execute the test runner via the signed Python executable:
```powershell
python -m pytest tests/ -v
```

Expected output:
```text
====================== 26 passed, 14 warnings in 21.93s =======================
```

---

## 9. Implementation Checklist

- [x] **Phase 0:** Prepare and inspect the existing project
- [x] **Phase 1:** Requirements and design specifications (`docs/`)
- [x] **Phase 2:** Development environment and project setup (`backend/`, `frontend/`, Git, `.env`)
- [x] **Phase 3:** Backend foundation with FastAPI (`backend/app/main.py`, CORS, modular routers)
- [x] **Phase 4:** Database models and resilient connection (`backend/app/database/`)
- [x] **Phase 5:** Frontend scaffold with React & Tailwind CSS (`frontend/`)
- [x] **Phase 6:** Resume upload & secure file handling (`private_uploads/`, size/type validation)
- [x] **Phase 7:** Resume parsing engine (PyMuPDF & python-docx extraction)
- [x] **Phase 8:** Job-source connector framework (`backend/app/job_sources/base.py`)
- [x] **Phase 9:** Multi-source job discovery connectors (`job_sources.py`, Himalayas, Adzuna)
- [x] **Phase 10:** Clean, normalize and deduplicate listings via SHA-256 hashes
- [x] **Phase 11:** Search preferences and job discovery query engine
- [x] **Phase 12:** Skill extraction and canonical taxonomy normalization
- [x] **Phase 13:** Semantic search and embedding integration
- [x] **Phase 14:** Multi-factor grounded match scoring (35/30/15/10/10 formula)
- [x] **Phase 15:** Grounded LLM explanations and non-hallucinated recommendations
- [x] **Phase 16:** LangGraph workflow orchestration
- [x] **Phase 17:** MCP tool integration
- [x] **Phase 18:** Results dashboard & score visualization
- [x] **Phase 19:** Saved jobs and application tracking Kanban lifecycle
- [x] **Phase 20:** Scheduled sync and alert feeds
- [x] **Phase 21:** Complete test suites and verification (26 tests passing)
- [x] **Phase 22:** Security, validation, CORS, and privacy protections
- [x] **Phase 23:** Deployment guidelines and configuration templates
- [x] **Phase 24:** Integrate existing job collection application (`job_agent.db` 218 jobs)

---

## 10. Known Limitations & Operating Notes

1. **Windows Smart App Control (SAC):** Direct execution of launcher `.exe` stubs (e.g., `.\.venv314\Scripts\pytest.exe`) is blocked by Windows 11 Smart App Control. Always execute tools through the signed Python interpreter: `python -m pytest <args>`.
2. **Node.js Environment:** The frontend requires Node.js v18+ installed on the host machine. If running in a fresh environment, install via `winget install OpenJS.NodeJS.LTS`.
3. **Database Portability:** The backend connects to PostgreSQL using the pure-Python `pg8000` driver. If PostgreSQL is offline, it automatically falls back to local SQLite storage to guarantee zero-downtime development and testing.
4. **Third-Party Job Feed Limits:** Public API feeds (such as Adzuna and Himalayas) enforce rate limits. The built-in caching and deduplication engine minimizes external API requests.
