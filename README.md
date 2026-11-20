# AI Job Search Agent

An AI-powered, multi-source job discovery and explainable resume-matching platform.

---

## 1. Project Overview

The **AI Job Search Agent** enables job seekers to:
1. Upload their resumes in PDF or DOCX format.
2. Extract candidate profiles and skills with AI and NLP understanding.
3. Review and correct extracted profiles so parsing errors do not affect matching.
4. Discover verified vacancies across multiple authorized job providers (e.g., Adzuna, Himalayas, The Muse).
5. Normalize and deduplicate listings from multiple feeds into a unified schema.
6. Rank opportunities using transparent multi-factor scoring (Skills, Semantic Fit, Experience, Education, Preferences).
7. Receive grounded, non-hallucinated explanations for why each job matches.
8. Save opportunities and track active applications via a Kanban board.

---

## 2. Architecture & Technologies

- **Backend:** FastAPI (Python 3.12/3.14) with async REST endpoints and Pydantic v2 schemas.
- **Frontend:** React 18, Vite, Tailwind CSS, Lucide React icons, and Axios.
- **Database:** PostgreSQL with SQLAlchemy 2.0 and Alembic migrations (with pure-Python `pg8000` driver for Windows compatibility).
- **Embeddings & Vector Search:** Sentence Transformers (`all-MiniLM-L6-v2`) and ChromaDB / pgvector.
- **AI & Orchestration:** Groq API (`openai/gpt-oss-20b`), LangChain, and LangGraph.
- **Tools Protocol:** Model Context Protocol (MCP) server integration.

---

## 3. Setup and Execution Instructions

### Prerequisites
- Python 3.12 or 3.14
- Git
- Node.js (v18+ LTS recommended)

### Backend Setup
1. Clone or open the project folder in PowerShell:
   ```powershell
   cd c:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent
   ```
2. Activate the virtual environment:
   ```powershell
   .\.venv314\Scripts\Activate.ps1
   ```
3. Run the automated quality test suite:
   ```powershell
   python -m pytest tests/test_phase2_quality.py -v
   ```

### Frontend Setup
1. Install Node.js if not yet installed:
   ```powershell
   winget install OpenJS.NodeJS.LTS
   ```
2. Navigate to the frontend directory and install dependencies:
   ```powershell
   cd frontend
   npm install
   ```
3. Start the Vite React development server:
   ```powershell
   npm run dev
   ```
   Open `http://localhost:5173` in your browser.

---

## 4. Environment Variables

Create a `.env` file in the project root based on `.env.example`:

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `APP_ENV` | Application environment | `development` |
| `APP_NAME` | Name of the application | `AI Job Search Agent` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+pg8000://postgres:postgres@localhost:5432/job_agent` |
| `SECRET_KEY` | JWT and session secret key | Secure 32-byte string |
| `FRONTEND_ORIGIN` | Allowed CORS origin | `http://localhost:5173` |
| `GROQ_API_KEY` | Groq API authentication key | `gsk_...` |
| `GROQ_MODEL` | Default LLM model | `openai/gpt-oss-20b` |
| `UPLOAD_DIRECTORY`| Storage folder for uploaded resumes | `private_uploads` |
| `MAX_UPLOAD_SIZE_MB` | Maximum allowed resume file size | `10` |

---

## 5. Development Roadmap & Status

- [x] **Phase 0:** Prepare and inspect the existing project
- [x] **Phase 1:** Requirements and design specifications (`docs/`)
- [x] **Phase 2:** Development environment and project setup (`backend/`, `frontend/`, Git, `.env`)
- [x] **Phase 3:** Backend foundation with FastAPI (`backend/app/main.py`, CORS, modular routers)
- [ ] **Phase 4:** Database design and PostgreSQL (Next)
- [ ] **Phase 5:** Frontend foundation with React
- [ ] **Phase 6:** Resume upload and secure file handling
- [ ] **Phase 7:** Resume parsing and candidate profile extraction
- [ ] **Phase 8:** Job-source connector framework
- [ ] **Phase 9:** Integrate first authorized job source
- [ ] **Phase 10:** Normalize, clean and deduplicate jobs
- [ ] **Phase 11:** Search preferences and job discovery
- [ ] **Phase 12:** Skill extraction and job understanding
- [ ] **Phase 13:** Embeddings and semantic search
- [ ] **Phase 14:** Job-match scoring and ranking
- [ ] **Phase 15:** LLM explanations and grounded recommendations
- [ ] **Phase 16:** LangGraph workflow
- [ ] **Phase 17:** MCP integration
- [ ] **Phase 18:** Job results dashboard
- [ ] **Phase 19:** Saved jobs and application tracking
- [ ] **Phase 20:** Notifications and scheduled searches
- [ ] **Phase 21:** Testing and evaluation
- [ ] **Phase 22:** Security, privacy and reliability
- [ ] **Phase 23:** Docker and deployment
- [ ] **Phase 24:** Integrate existing job-collection project (LAST)

---

## 6. Known Limitations at Current Stage

- **Node.js Installation:** Requires manual installation of Node.js (`winget install OpenJS.NodeJS.LTS`) before running `npm install` in `frontend/`.
- **PostgreSQL Setup:** Database container or local PostgreSQL service will be configured during Phase 4.
- **Windows App Control Policy:** Direct launcher `.exe` calls in user scripts folders are blocked by Windows 11 Smart App Control. Always invoke Python tools via `python -m <module>` (e.g. `python -m pytest`).
