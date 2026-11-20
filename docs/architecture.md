# System Architecture & Technical Design (Phase 1)

**Project:** AI Job Search Agent  
**Architecture Pattern:** Modular Monolith (FastAPI) + Single-Page Application (React)  

---

## 1. High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph Client ["Client Layer (Frontend)"]
        UI["React + Vite + Tailwind CSS"]
        UI_Upload["Resume Uploader"]
        UI_Profile["Profile Editor"]
        UI_Search["Multi-Filter Search"]
        UI_Results["Job Results & Match Diagnosis"]
        UI_Tracker["Application Kanban Board"]
    end

    subgraph Gateway ["API & Orchestration Layer (FastAPI)"]
        API["FastAPI REST Endpoints (/api/v1)"]
        Auth["JWT Authentication & Rate Limiting"]
        Router_Resume["Resumes Router"]
        Router_Jobs["Jobs Router"]
        Router_Matches["Matches Router"]
        Router_Apps["Applications Router"]
    end

    subgraph Processing ["Core Processing & AI Services"]
        Parser["PyMuPDF + python-docx Extractor"]
        SkillNorm["Skill Normalization Engine (SKILL_ALIASES)"]
        Connectors["Job Connector Framework (BaseJobConnector)"]
        Dedupe["Deduplication & Content Hashing"]
        Embedder["Sentence Transformers (all-MiniLM-L6-v2)"]
        Scorer["Multi-Factor Scoring Engine"]
        Workflow["LangGraph Agent Orchestration"]
        LLM["Groq / Ollama Grounded Explainer"]
        MCP["Model Context Protocol Server"]
    end

    subgraph Data ["Persistence & External Providers"]
        Postgres[("PostgreSQL 15+ & pgvector")]
        FileStore[("Encrypted Local File Storage")]
        Ext_Adzuna["Adzuna API"]
        Ext_Himalayas["Himalayas Feed"]
        Ext_Muse["The Muse API"]
        Ext_Legacy["[Phase 24] User Legacy Job Collector"]
    end

    UI --> API
    API --> Auth
    Auth --> Router_Resume & Router_Jobs & Router_Matches & Router_Apps

    Router_Resume --> Parser --> SkillNorm --> Postgres
    Router_Resume --> FileStore
    Router_Jobs --> Connectors
    Connectors --> Ext_Adzuna & Ext_Himalayas & Ext_Muse
    Connectors -.-> Ext_Legacy
    Connectors --> Dedupe --> Postgres

    Router_Matches --> Embedder & Scorer & Workflow
    Embedder --> Postgres
    Workflow --> LLM
    Scorer --> Postgres

    MCP --> API
```

---

## 2. Subsystem Descriptions & Responsibilities

### 2.1 Client Layer (React + Tailwind CSS)
- **Framework:** React 18+ bootstrapped with Vite for fast HMR.
- **Styling:** Tailwind CSS with Lucide React icons.
- **Responsibilities:**
  - Rendering UI views and managing client-side form state.
  - Making authenticated HTTP requests to the FastAPI backend.
  - Handling file drag-and-drop with client-side format/size validation.
  - Displaying interactive score breakdowns and radar/bar charts for skill gaps.

### 2.2 Backend Gateway (FastAPI)
- **Framework:** FastAPI with Python 3.12, Uvicorn, and Starlette.
- **Responsibilities:**
  - Request routing, dependency injection (`get_db`, `get_current_user`).
  - Request/response payload validation via Pydantic v2 schemas.
  - CORS security policies restricting access to allowed origins.
  - Centralized exception handling returning standardized error envelopes.

### 2.3 Resume Intelligence Pipeline
- **Libraries:** `PyMuPDF` (`fitz`), `python-docx`, regular expression normalizers.
- **Responsibilities:**
  - High-fidelity text extraction preserving layout cues and structural headings.
  - Extraction of education, career experience, and projects.
  - Canonical skill mapping: maps noisy phrases (e.g., `"py"`, `"python3"`) to standard names (`"Python"`).
  - Emits candidate profile vectors for semantic retrieval.

### 2.4 Job Connector Framework (`BaseJobConnector`)
- **Pattern:** Abstract Base Class with template methods for pagination, rate limiting, and timeout management.
- **Responsibilities:**
  - Querying authorized remote APIs (`Adzuna`, `Himalayas`, `The Muse`, `Arbeitnow`).
  - Transforming provider-specific payloads into the standard `CommonJobRecord`.
  - Handling provider network failures gracefully without blocking other connectors.

### 2.5 Normalization & Deduplication Subsystem
- **Responsibilities:**
  - Standardizing employment types (`full_time`, `contract`, `internship`) and work arrangements (`remote`, `hybrid`, `on_site`).
  - Generating SHA-256 content hashes based on normalized `(title, company, location, arrangement)` tuples.
  - Merging duplicate job cards while retaining all verified application links and provider attribution.

### 2.6 Multi-Factor Matching & Scoring Engine
- **Scoring Weights:**
  $$\text{Overall Score} = 0.35 \times S_{\text{skills}} + 0.30 \times S_{\text{semantic}} + 0.15 \times S_{\text{experience}} + 0.10 \times S_{\text{education}} + 0.10 \times S_{\text{preference}}$$
- **Responsibilities:**
  - Computing deterministic skill overlap (precision/recall of required vs. candidate skills).
  - Cosine similarity between candidate profile vector and job description vector.
  - Hard constraint checks (location eligibility, visa/country restrictions).
  - Graceful fallback: If vector or LLM services fail, the engine degrades safely to keyword and rule-based scoring without throwing a 500 error.

### 2.7 LangGraph Agent Orchestration & Grounded LLM
- **Framework:** LangGraph + LangChain-Groq / ChatOllama.
- **Responsibilities:**
  - Coordinating the multi-step job evaluation graph.
  - Generating factual, grounded explanations of matches:
    - Strictly citing phrases present in both the resume and the job listing.
    - Zero tolerance for hallucinated qualifications, salaries, or fake company openings.

### 2.8 MCP (Model Context Protocol) Server
- **Responsibilities:**
  - Exposing internal capabilities (`search_jobs`, `get_job_details`, `get_candidate_profile`) as standard MCP tools.
  - Allows future integration with external agentic workflows and developer tool suites.

---

## 3. Security, Privacy & Compliance Architecture

1. **Storage Isolation:** Uploaded resumes are stored in a private directory outside web server root with randomly generated UUID filenames. Raw files are never exposed publicly.
2. **Secrets Protection:** No API keys in client-side bundles or Git repositories. Loaded via `pydantic-settings` from root `.env`.
3. **No Unauthorized Scraping:**
   - Complies strictly with website Terms of Service.
   - For platforms without open APIs (LinkedIn, Indeed, Naukri), the system generates transparent search query links for the user to view in the browser rather than running prohibited scraping scripts.
4. **Data Deletion & User Rights:** Endpoints provided to wipe resumes and candidate profile history on demand.
