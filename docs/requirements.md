# System Requirements Specification (Phase 1)

**Project:** AI Job Search Agent  
**Version:** 1.0.0  
**Status:** Approved Specification  

---

## 1. Product Vision & Scope

The **AI Job Search Agent** is an end-to-end web platform designed to streamline the career discovery journey. It empowers job seekers to upload resumes, review extracted candidate profiles, search multiple authorized job providers simultaneously, receive explainable match scores, and track applications through a unified dashboard.

### 1.1 Guiding Principles
- **Transparency:** Match scores must not be black-box numbers. Every score is broken down into constituent factors: Required Skills, Semantic Fit, Experience Level, Education, and Preferences.
- **Truthfulness (No Hallucinations):** The system only recommends real, verified job listings with valid original URLs. An LLM must never invent job openings, salaries, employers, or qualifications.
- **Authorized Access:** No scraping of platforms that forbid automation (e.g., LinkedIn, Naukri, Indeed web scraping). Instead, use official APIs, approved feeds, or transparent external search redirect links.
- **Data Privacy:** Resumes and user profiles remain private to the user and are never used to train public models.

---

## 2. User Stories & Acceptance Criteria

### Story 1: Candidate Resume Ingestion
* **As a** job seeker,  
* **I want to** upload my resume in PDF or DOCX format,  
* **So that** the system can automatically extract my skills, education, and experience without manual data entry.
* **Acceptance Criteria:**
  - Accepts `.pdf` and `.docx` files up to 10 MB.
  - Rejects unsupported extensions and corrupted files with descriptive error messages.
  - Generates a persistent file storage record and isolates file access by user ID.

### Story 2: Profile Review & Correction
* **As a** candidate,  
* **I want to** inspect and edit the extracted profile and skill tags,  
* **So that** parser misinterpretations do not penalize my job match scores.
* **Acceptance Criteria:**
  - Displays extracted skills, summary, education, and experience in an editable form.
  - Allows adding missing skills and removing false positives.
  - Saves updates to the database and uses the edited profile for subsequent matching.

### Story 3: Multi-Source Job Discovery
* **As a** job seeker,  
* **I want to** search multiple job providers (e.g., Adzuna, Himalayas, The Muse) in a single query,  
* **So that** I don't have to visit dozens of separate job boards.
* **Acceptance Criteria:**
  - Queries all enabled job provider connectors concurrently.
  - Normalizes results into a unified data structure (`CommonJobRecord`).
  - Gracefully handles provider rate limits or downtime without failing the entire search.

### Story 4: Intelligent Deduplication
* **As a** user,  
* **I want to** see identical job postings across multiple feeds combined into a single entry,  
* **So that** my search feed is not cluttered with duplicate listings.
* **Acceptance Criteria:**
  - Identifies duplicates using normalized title, company, location, and URL heuristics.
  - Preserves all original provider attribution links on the consolidated card.

### Story 5: Multi-Factor Match Scoring & Grounded Explanation
* **As a** job seeker,  
* **I want to** see a transparent match percentage and an evidence-based explanation for each job,  
* **So that** I know why I am a good fit and which skills I may be missing.
* **Acceptance Criteria:**
  - Displays an overall score (0–100%) and a breakdown across 5 factors:
    - Skills match (35%)
    - Semantic similarity (30%)
    - Experience fit (15%)
    - Education fit (10%)
    - Preferences alignment (10%)
  - Highlights verified matched skills and explicit missing skills.
  - Provides a concise 1–2 sentence explanation grounded strictly in the resume and job description text.

### Story 6: Application Management & Tracking
* **As a** user,  
* **I want to** bookmark interesting jobs and update their application status (Saved, Applied, Interviewing, Offered, Rejected),  
* **So that** I can track my entire job hunt in one place.
* **Acceptance Criteria:**
  - One-click bookmarking from the results feed.
  - Dashboard view showing saved jobs and pipeline status.
  - Editable personal notes and interview dates for tracked applications.

---

## 3. User Inputs & Application Outputs

### 3.1 Input Specifications
| Input Field | Type | Required? | Constraints / Validation |
| :--- | :--- | :--- | :--- |
| **Resume File** | Binary (.pdf, .docx) | Yes (for resume match) | Max 10 MB, valid MIME type |
| **Job Title / Keyword** | Text String | Optional | 1–100 characters |
| **Preferred Location** | Text String | Optional | City, Region, or Country |
| **Work Arrangement** | Select Enum | Optional | `Any`, `Remote`, `Hybrid`, `On-site` |
| **Employment Type** | Select Enum | Optional | `Any`, `Full-time`, `Part-time`, `Contract`, `Internship` |
| **Min Salary** | Integer | Optional | Positive integer |
| **Experience Level** | Select Enum | Optional | `Entry`, `Mid`, `Senior`, `Lead` |

### 3.2 Output Specifications
| Output Field | Type | Description |
| :--- | :--- | :--- |
| **Job Title & Company** | String | Exact role title and employing company |
| **Location & Arrangement** | String | Geographical base and remote policy |
| **Compensation** | String / Null | Salary range with currency if provided by source |
| **Overall Match Score** | Integer (0–100) | Weighted multi-factor suitability score |
| **Matched Skills** | Array[String] | Skills present in both candidate profile and job posting |
| **Skill Gaps** | Array[String] | Key required skills missing from the candidate profile |
| **Match Explanation** | String | Grounded AI reasoning explaining the fit |
| **Original Job URL** | URL | Traceable direct link to employer or provider post |
| **Source Attribution** | String | Provider name (e.g., Adzuna, Himalayas) |

---

## 4. Non-Functional Requirements (NFRs)

1. **Performance & Latency:**
   - Resume parsing: under 3 seconds for standard resumes up to 5 pages.
   - Job search aggregation: under 5 seconds across 3 active provider connectors.
   - Vector semantic similarity calculation: under 500 ms for batches up to 100 jobs.
2. **Security & Data Protection:**
   - Passwords hashed using bcrypt/Argon2.
   - API endpoints authenticated via JWT bearer tokens.
   - CORS restricted to registered frontend development and production origins.
   - Uploaded resumes stored outside the public document root in private directory storage.
3. **Reliability & Resilience:**
   - Fallback hierarchy: if the LLM provider (Groq) is unreachable, fall back gracefully to local deterministic rules and semantic embeddings without crashing.
   - Database operations wrapped in transactions.
4. **Maintainability:**
   - Strictly typed data models using Pydantic v2.
   - Asynchronous I/O using FastAPI and `httpx`.
   - Comprehensive unit and integration test coverage with Pytest.
