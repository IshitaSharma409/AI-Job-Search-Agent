# AI Job Search Agent

## End-to-End Implementation Guide: From Empty Project to Deployed Application

**Document purpose:** A practical, step-by-step build guide explaining
what to build, how to build it, which technology to use, why it is
needed, how components connect, and how to test each stage.

**Project goal:** Build a web application where a user uploads a resume,
reviews an extracted candidate profile, searches jobs from multiple
permitted sources, receives explainable resume-to-job matches, and
manages saved jobs and applications.

**Deferred requirement:** Connect the user's existing job-collection
application as an additional source only after the new application is
implemented, tested and working.

------------------------------------------------------------------------

# Contents

1.  Product scope and rules
2.  How the complete application works
3.  Architecture and technology responsibilities
4.  Phase 0 --- Prepare and inspect the existing project
5.  Phase 1 --- Requirements and design
6.  Phase 2 --- Development environment and project setup
7.  Phase 3 --- Backend foundation with FastAPI
8.  Phase 4 --- Database design and PostgreSQL
9.  Phase 5 --- Frontend foundation with React
10. Phase 6 --- Resume upload and secure file handling
11. Phase 7 --- Resume parsing and candidate profile extraction
12. Phase 8 --- Job-source connector framework
13. Phase 9 --- Integrate the first authorized job source
14. Phase 10 --- Normalize, clean and deduplicate jobs
15. Phase 11 --- Search preferences and job discovery
16. Phase 12 --- Skill extraction and job understanding
17. Phase 13 --- Embeddings and semantic search
18. Phase 14 --- Job-match scoring and ranking
19. Phase 15 --- LLM explanations and grounded recommendations
20. Phase 16 --- LangGraph workflow
21. Phase 17 --- MCP integration
22. Phase 18 --- Job results dashboard
23. Phase 19 --- Saved jobs and application tracking
24. Phase 20 --- Notifications and scheduled searches
25. Phase 21 --- Testing and evaluation
26. Phase 22 --- Security, privacy and reliability
27. Phase 23 --- Docker and deployment
28. Phase 24 --- Integrate the existing job-collection project (LAST)
29. Suggested final folder structure
30. Environment variables
31. Development checklist and completion criteria
32. Learning plan and interview explanation

------------------------------------------------------------------------

# 1. Product scope and rules

## 1.1 Main user journey

A user should be able to:

1.  Register and log in.
2.  Upload a PDF or DOCX resume.
3.  See the information extracted from the resume.
4.  Correct information that was extracted incorrectly.
5.  Select job preferences such as role, location, experience and
    remote/on-site preference.
6.  Search jobs from the job sources the application is authorized to
    access.
7.  See all returned jobs in one consistent format.
8.  Avoid seeing duplicate listings repeatedly.
9.  See a match score and a clear explanation for each job.
10. See missing or preferred skills.
11. Open the original job listing on the provider's website.
12. Save a job and track its application status.
13. Optionally receive alerts for newly discovered jobs.

## 1.2 What the first version should and should not do

### Build in the first useful version

-   Resume upload and parsing.
-   Candidate profile review.
-   One working job-source integration.
-   Common job data format.
-   Job storage.
-   Basic filters.
-   Transparent rule-based match scoring.
-   Job results page with original links.

### Add after the first useful version

-   More job-source connectors.
-   Semantic embeddings.
-   Improved ranking and evaluation.
-   LLM-generated explanations.
-   LangGraph orchestration.
-   MCP tool integration.
-   Notifications and automation.
-   Advanced analytics.

### Do not make these assumptions

-   Do not assume LinkedIn or Naukri provides unrestricted public API
    access.
-   Do not assume scraping is allowed simply because a page is public.
-   Do not invent salary, location, experience or job details when a
    source does not provide them.
-   Do not use an LLM as the only authority for match scores.
-   Do not automatically apply to jobs or contact recruiters without
    explicit user approval.
-   Do not connect the old job-collection project during the initial
    build.

## 1.3 Job-source access rule

For every provider, verify current developer documentation, access
approval, partnership requirements, terms of service, rate limits and
permitted use before implementation.

Possible source categories:

-   Official provider APIs.
-   Approved partner APIs.
-   Permitted feeds or data exports.
-   Company career-site APIs or feeds where allowed.
-   User-provided job links.
-   Other legally and contractually permitted sources.

Adzuna may be a practical first API to investigate. LinkedIn, Naukri and
Indeed must be integrated only through access methods that are actually
available and permitted for the project. Keep each provider optional so
the application can continue working when one source is unavailable.

------------------------------------------------------------------------

# 2. How the complete application works

``` text
                         USER
                           |
                           v
                    REACT FRONTEND
      Upload resume | Profile | Search | Job results
                           |
                           v
                    FASTAPI BACKEND
        Authentication | API endpoints | Validation
                           |
              +------------+-------------+
              |                          |
              v                          v
        RESUME PIPELINE             JOB DISCOVERY
        Read PDF/DOCX               Source connectors
        Extract text                Search providers
        Extract profile             Fetch job details
              |                          |
              v                          v
       CANDIDATE PROFILE           RAW JOB RECORDS
              |                          |
              +------------+-------------+
                           |
                           v
                NORMALIZATION AND CLEANING
             Common schema | Validation | Deduplication
                           |
                           v
                     POSTGRESQL
              Users | Profiles | Jobs | Applications
                           |
                           v
                    MATCHING ENGINE
          Skills | Requirements | Semantic similarity
                           |
                           v
                    RANKING ENGINE
               Suitability score and ordering
                           |
                           v
                 EXPLANATION / CAREER HELP
              Evidence-based match and skill gaps
                           |
                           v
                    REACT DASHBOARD
              Jobs | Scores | Links | Saved jobs
```

The initial backend should be a **modular monolith**: one FastAPI
application with separate modules for resumes, jobs, matching, agents
and database access. This is easier to develop and debug than starting
with many independent microservices.

------------------------------------------------------------------------

# 3. Technology responsibilities: simple explanation

  -----------------------------------------------------------------------
  Technology              Simple explanation      Where it is used
  ----------------------- ----------------------- -----------------------
  Python                  Main programming        Backend, parsing, AI
                          language                and ML

  React                   Builds what the user    Web interface
                          sees                    

  Tailwind CSS            Helps style the         Layout and design
                          interface               

  FastAPI                 Receives requests and   Backend APIs
                          connects frontend to    
                          Python logic            

  Pydantic                Checks that data has    API and AI output
                          the expected shape      validation

  PyMuPDF                 Reads text from PDFs    Resume parsing

  python-docx             Reads Word documents    Resume parsing

  spaCy                   Processes text and      Skills and entity
                          identifies useful       extraction
                          language patterns       

  LLM                     Understands and         Structured extraction
                          generates language      and explanations

  Sentence Transformers   Converts text into      Semantic matching
                          numerical vectors       

  Scikit-learn            Provides classical ML   Baseline ranking and
                          algorithms and          experiments
                          evaluation tools        

  PostgreSQL              Stores organized        Main database
                          application records     

  pgvector                Adds vector search to   Embedding search
                          PostgreSQL              

  SQLAlchemy              Helps Python work with  Database layer
                          database tables         

  LangGraph               Coordinates a           Agent workflow
                          multi-step AI workflow  

  MCP                     Standard way for        Tool integration
                          compatible AI clients   
                          to use tools and        
                          resources               

  Redis                   Fast cache and message  Optional background
                          broker                  work

  Celery                  Runs queued tasks in    Longer-running searches
                          separate workers        

  Pytest                  Runs automated tests    Quality checks

  Docker                  Packages software and   Consistent deployment
                          dependencies            

  Git/GitHub              Tracks code history and Version control
                          collaboration           
  -----------------------------------------------------------------------

Use a technology because it solves a real problem. Do not add every tool
on the first day.

------------------------------------------------------------------------

# 4. Phase 0 --- Prepare and inspect the existing project

**Goal:** Understand what already exists before changing it.

The project path provided is:

``` text
C:\Users\ishit\OneDrive\Desktop\AI_Job_Search_Agent
```

## Step 0.1 --- Open the project

1.  Open Visual Studio Code.
2.  Select **File → Open Folder**.
3.  Choose `AI_Job_Search_Agent`.
4.  Open the integrated terminal.
5.  Run:

``` powershell
pwd
Get-ChildItem
```

These commands show the current folder and its contents.

## Step 0.2 --- Inspect the current code

Look for:

-   Existing Python files.
-   Existing frontend files.
-   Existing requirements or package files.
-   Resume parsing logic.
-   Job-search logic.
-   Existing database files.
-   Existing API integrations.
-   Environment files.
-   Existing Git configuration.

Do not delete or overwrite existing work before understanding it.

## Step 0.3 --- Create a safe checkpoint

If Git is already initialized:

``` powershell
git status
git add .
git commit -m "Checkpoint before architecture implementation"
```

If the project is not under Git, initialize it only after reviewing what
should be excluded. Never commit API keys, passwords, private resumes or
other secrets.

## Step 0.4 --- Make a feature inventory

Create `docs/current_project_review.md` and write:

-   What already works?
-   What is incomplete?
-   What code can be reused?
-   What should be redesigned?
-   Which API keys or provider accounts are required?
-   Which files contain sensitive information?

**Deliverable:** A clear understanding of the starting project.

**Completion test:** You can explain the current code structure without
guessing.

------------------------------------------------------------------------

# 5. Phase 1 --- Requirements and design

**Goal:** Decide what the application should do before implementation.

## Step 1.1 --- Define user inputs

Initial user inputs:

-   Resume file.
-   Desired role or roles.
-   Preferred location.
-   Remote, hybrid or on-site preference.
-   Experience range.
-   Employment type.
-   Optional salary preference.
-   Optional skills or keywords.

Do not make every preference mandatory. Let users search with partial
information.

## Step 1.2 --- Define application outputs

The application should display:

-   Job title.
-   Company.
-   Location.
-   Employment type.
-   Experience requirements when available.
-   Salary when provided by the source.
-   Source platform.
-   Original job URL.
-   Posting date when available.
-   Match score.
-   Matching skills.
-   Missing or unverified requirements.
-   Explanation of the match.

## Step 1.3 --- Write user stories

Examples:

-   As a user, I want to upload a resume so that the application can
    understand my profile.
-   As a user, I want to correct extracted information so that incorrect
    parsing does not affect recommendations.
-   As a user, I want to search several job sources in one place.
-   As a user, I want to understand why a job was recommended.
-   As a user, I want to save a job and record whether I applied.

## Step 1.4 --- Design screens

Plan these screens:

1.  Login and registration.
2.  Welcome/dashboard page.
3.  Resume upload.
4.  Candidate profile review.
5.  Search preferences.
6.  Job results.
7.  Job detail and match explanation.
8.  Saved jobs.
9.  Application tracker.
10. Settings and privacy controls.

Use simple wireframes first. Do not spend time polishing colors before
the workflow is working.

## Step 1.5 --- Design the API and database

Write the API list and initial database entities before coding. These
designs will be refined as the project develops.

**Deliverables:**

-   `docs/requirements.md`
-   `docs/screen_design.md`
-   `docs/api_design.md`
-   `docs/database_design.md`

**Completion test:** Every planned screen has a clear purpose and every
feature has an identifiable backend operation.

------------------------------------------------------------------------

# 6. Phase 2 --- Development environment and project setup

**Goal:** Prepare a repeatable development environment.

## Step 2.1 --- Install or verify tools

Check that these are installed:

-   Python.
-   Git.
-   Node.js and npm.
-   Visual Studio Code.
-   PostgreSQL.
-   A browser.
-   Docker Desktop later, when containerization begins.

Check versions:

``` powershell
python --version
git --version
node --version
npm --version
```

If a command is not recognized, install the relevant tool and reopen the
terminal.

## Step 2.2 --- Create the backend virtual environment

From the project root:

``` powershell
mkdir backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

A virtual environment keeps project Python packages separate from other
Python projects.

If PowerShell blocks activation, follow the safe execution-policy
guidance for your Windows setup rather than changing system-wide
security settings unnecessarily.

## Step 2.3 --- Install initial backend dependencies

Start with the essentials:

``` powershell
pip install fastapi "uvicorn[standard]" pydantic-settings
pip install sqlalchemy psycopg[binary] alembic
pip install python-multipart pymupdf python-docx
pip install pytest httpx
```

Install AI/ML packages when those phases begin:

``` powershell
pip install pandas numpy scikit-learn spacy sentence-transformers
```

Install LangGraph, the relevant LLM SDK and MCP SDK in their own later
steps. Check current package documentation and compatible versions
before installing them.

Save dependencies:

``` powershell
pip freeze > requirements.txt
```

For a more maintainable project, later replace an unreviewed full freeze
with a deliberately maintained dependency list and pinned versions.

## Step 2.4 --- Create the frontend

From the project root:

``` powershell
npm create vite@latest frontend -- --template react
cd frontend
npm install
npm install axios
npm run dev
```

Vite creates a React development application. Axios is one option for
making HTTP requests; the browser's built-in `fetch` is also suitable.

## Step 2.5 --- Create a Git checkpoint

Create `.gitignore` at the project root. Exclude at least:

``` text
.venv/
__pycache__/
.env
.env.*
!.env.example
node_modules/
dist/
uploads/
*.log
.pytest_cache/
```

Review the ignore rules so that source code, safe sample data and
documentation remain tracked.

**Deliverable:** A working empty React frontend and an activated Python
backend environment.

------------------------------------------------------------------------

# 7. Phase 3 --- Backend foundation with FastAPI

**Goal:** Create the API server that connects the frontend to
application logic.

## Step 3.1 --- Create the initial backend structure

``` text
backend/
  app/
    __init__.py
    main.py
    api/
      __init__.py
    core/
      __init__.py
      config.py
    schemas/
      __init__.py
    services/
      __init__.py
    database/
      __init__.py
  requirements.txt
```

## Step 3.2 --- Create the FastAPI application

In `backend/app/main.py`:

``` python
from fastapi import FastAPI

app = FastAPI(
    title="AI Job Search Agent",
    version="0.1.0"
)

@app.get("/health")
def health_check():
    return {"status": "ok"}
```

Run from the `backend` folder:

``` powershell
uvicorn app.main:app --reload
```

Open:

``` text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/docs
```

`/docs` displays interactive API documentation generated by FastAPI.

## Step 3.3 --- Configure CORS

During local development, React and FastAPI usually run on different
ports. Configure Cross-Origin Resource Sharing (CORS) to allow only the
frontend development origin.

Do not use unrestricted origins in production.

## Step 3.4 --- Add routers

Keep each feature in its own router:

-   `resumes.py`
-   `jobs.py`
-   `profiles.py`
-   `applications.py`

The main application includes these routers.

**Why:** This keeps API definitions organized as the project grows.

**Completion test:** The health endpoint works and the interactive API
documentation loads.

------------------------------------------------------------------------

# 8. Phase 4 --- Database design and PostgreSQL

**Goal:** Save users, profiles, jobs and application activity
permanently.

## Step 4.1 --- Why use a database?

A Python variable disappears when the server stops. A database stores
records so they remain available after restarting the application.

PostgreSQL is suitable for structured records and can later use pgvector
for embeddings.

## Step 4.2 --- Initial tables

### `users`

-   `id`
-   `email`
-   `password_hash`
-   `created_at`
-   `is_active`

### `resumes`

-   `id`
-   `user_id`
-   `original_filename`
-   `storage_key`
-   `file_type`
-   `uploaded_at`
-   `processing_status`

### `candidate_profiles`

-   `id`
-   `user_id`
-   `resume_id`
-   `full_name` (only if needed)
-   `summary`
-   `education`
-   `experience`
-   `projects`
-   `updated_at`

### `candidate_skills`

-   `id`
-   `profile_id`
-   `skill_name`
-   `skill_category`
-   `proficiency` (optional and only if supported by evidence)

### `job_sources`

-   `id`
-   `source_name`
-   `is_enabled`
-   `configuration_reference`

Never store API secrets as ordinary unprotected database values.

### `jobs`

-   `id`
-   `source_id`
-   `source_job_id`
-   `title`
-   `company`
-   `location`
-   `description`
-   `employment_type`
-   `experience_required`
-   `salary_min`
-   `salary_max`
-   `currency`
-   `job_url`
-   `posted_at`
-   `collected_at`
-   `content_hash`

### `job_matches`

-   `id`
-   `user_id`
-   `job_id`
-   `overall_score`
-   `skills_score`
-   `semantic_score`
-   `experience_score`
-   `education_score`
-   `preference_score`
-   `explanation_status`
-   `created_at`

### `saved_jobs`

-   `id`
-   `user_id`
-   `job_id`
-   `saved_at`

### `applications`

-   `id`
-   `user_id`
-   `job_id`
-   `status`
-   `applied_at`
-   `notes`
-   `updated_at`

## Step 4.3 --- Define relationships

Examples:

-   One user can have multiple resumes.
-   One user has a current or selected candidate profile.
-   One source can provide many jobs.
-   One job can have match records for many users.
-   One user can save many jobs.
-   One user can track many applications.

Use foreign keys to maintain relationships.

## Step 4.4 --- Connect SQLAlchemy

SQLAlchemy provides a Python interface for database operations. Define
database models, sessions and repositories.

Use Alembic for schema migrations. A migration records a database
structure change, so development and deployment environments can be
updated in a controlled way.

## Step 4.5 --- Add indexes

Consider indexes on:

-   User IDs.
-   Job source and source job ID.
-   Normalized job URL.
-   Job title and location.
-   Posting and collection timestamps.
-   Application owner and status.

**Completion test:** The backend can create, read, update and delete
test records through SQLAlchemy.

------------------------------------------------------------------------

# 9. Phase 5 --- Frontend foundation with React

**Goal:** Build the interface users interact with.

## Step 5.1 --- Organize frontend components

``` text
frontend/src/
  components/
    Navbar.jsx
    ResumeUploader.jsx
    ProfileSummary.jsx
    SearchFilters.jsx
    JobCard.jsx
    MatchScore.jsx
  pages/
    Dashboard.jsx
    UploadResume.jsx
    JobResults.jsx
    SavedJobs.jsx
    Applications.jsx
  services/
    api.js
  App.jsx
  main.jsx
```

## Step 5.2 --- Connect frontend to backend

Create `services/api.js` to centralize HTTP requests.

Use the backend base URL from frontend environment configuration. Do not
hardcode secret API keys in frontend code.

## Step 5.3 --- Build the pages in a useful order

1.  Dashboard shell.
2.  Resume upload screen.
3.  Candidate profile screen.
4.  Search preference form.
5.  Job result list.
6.  Job detail and match explanation.
7.  Saved jobs.
8.  Application tracker.

## Step 5.4 --- Add loading and error states

Show clear states for:

-   Uploading.
-   Processing.
-   Searching.
-   No results.
-   Provider unavailable.
-   Invalid file.
-   Server error.

**Completion test:** The React interface can call the FastAPI health
endpoint and display its response.

------------------------------------------------------------------------

# 10. Phase 6 --- Resume upload and secure file handling

**Goal:** Let users upload a resume safely.

## Step 6.1 --- Build the upload API

Endpoint:

``` text
POST /api/resumes
```

The endpoint should:

1.  Require an authenticated user.
2.  Accept a multipart file upload.
3.  Check allowed file extensions and actual file content.
4.  Enforce a maximum file size.
5.  Generate a safe internal filename.
6.  Store the file in private storage.
7.  Create a resume database record.
8.  Return a resume ID and processing status.

## Step 6.2 --- Do not trust filenames

A filename extension alone does not prove the file is a valid PDF or
DOCX.

Validate file type and content. Avoid using the original filename as a
filesystem path. Protect against malicious or malformed documents.

## Step 6.3 --- Store files privately

For local development, use a private uploads directory excluded from
Git. For deployment, use private object storage or an equivalent secure
file store.

Keep file metadata in PostgreSQL and file contents in storage.

## Step 6.4 --- Connect the React uploader

The frontend should:

1.  Let the user choose a file.
2.  Show the selected filename.
3.  Send the file to the upload API.
4.  Show upload progress or processing status.
5.  Display a useful error if the upload fails.

**Completion test:** A valid test resume uploads and its metadata is
saved. An unsupported or oversized file is rejected.

------------------------------------------------------------------------

# 11. Phase 7 --- Resume parsing and candidate profile extraction

**Goal:** Convert a resume document into structured candidate
information.

## Step 7.1 --- Extract raw text

Use:

-   PyMuPDF for PDFs.
-   python-docx for DOCX files.

The parser should return text and useful metadata such as page count.
Some resumes are scanned images rather than text PDFs; those may require
an OCR stage later.

## Step 7.2 --- Clean extracted text

Examples of cleanup:

-   Remove repeated whitespace.
-   Normalize line endings.
-   Remove clearly duplicated page headers and footers where possible.
-   Preserve meaningful section headings.
-   Keep the original extracted text available for debugging in
    appropriately protected storage.

Do not remove meaningful punctuation or dates indiscriminately.

## Step 7.3 --- Identify resume sections

Identify sections such as:

-   Contact details.
-   Summary.
-   Skills.
-   Education.
-   Experience.
-   Projects.
-   Certifications.

spaCy rules, patterns and custom logic can help. Resume formats vary, so
parsing must be tested on several layouts.

## Step 7.4 --- Use an LLM for structured extraction where useful

Provide the extracted text and ask the model to return a predefined
schema.

Example:

``` json
{
  "skills": ["Python", "SQL", "Machine Learning"],
  "education": [
    {
      "degree": "MSc Data Science",
      "institution": "Example University"
    }
  ],
  "experience": [],
  "projects": [],
  "certifications": []
}
```

The model should return unknown fields as null or empty rather than
guessing.

## Step 7.5 --- Validate output with Pydantic

Define models for:

-   Skill.
-   Education.
-   Experience.
-   Project.
-   Certification.
-   Candidate profile.

Reject or repair invalid structures. Keep the source text or evidence
associated with extracted claims where practical.

## Step 7.6 --- Let users review the profile

Display extracted information in editable fields.

The user should confirm or correct:

-   Skills.
-   Education.
-   Experience.
-   Projects.
-   Certifications.
-   Desired role and preferences.

Do not treat a model-extracted statement as verified until the user
confirms it or the system has other reliable evidence.

**Completion test:** A resume can be parsed, converted into a validated
profile, edited by the user and saved.

------------------------------------------------------------------------

# 12. Phase 8 --- Job-source connector framework

**Goal:** Make it possible to add providers without rewriting the search
and matching system.

## Step 8.1 --- Understand the connector idea

Each provider has a different API response format. A connector is a
small adapter that understands one provider and returns a common
internal format.

For example:

``` text
job_sources/
  base.py
  adzuna.py
  linkedin.py
  naukri.py
  indeed.py
```

Provider files should only be implemented when an authorized access
method has been confirmed.

## Step 8.2 --- Define a common interface

The base connector should define operations such as:

-   Search jobs.
-   Retrieve job details if supported.
-   Normalize provider response.
-   Handle provider errors.
-   Respect provider rate limits.

Use an abstract class or a clearly defined protocol so every connector
follows the same contract.

## Step 8.3 --- Define the common job schema

Example:

``` python
class JobRecord:
    title: str
    company: str | None
    location: str | None
    description: str | None
    source: str
    source_job_id: str | None
    job_url: str
    posted_at: str | None
    salary_min: float | None
    salary_max: float | None
    currency: str | None
```

In the actual project, use Pydantic for validation and include
additional fields as needed.

## Step 8.4 --- Handle source failures

One source failing should not stop all other sources.

Return a result per provider:

-   Successful results.
-   Empty result.
-   Provider temporarily unavailable.
-   Rate limited.
-   Authentication or permission failure.

Log technical error details securely, but do not expose secrets to the
user.

**Completion test:** A fake/mock connector and one real connector can
both return the same common schema.

------------------------------------------------------------------------

# 13. Phase 9 --- Integrate the first authorized job source

**Goal:** Prove the job discovery pipeline with one real provider before
adding many.

## Step 9.1 --- Choose a provider

Investigate a provider with a documented API and access suitable for the
project. Adzuna is one candidate to investigate.

Before using it:

1.  Read its current API documentation.
2.  Check registration requirements.
3.  Obtain credentials if required.
4.  Read permitted-use conditions.
5.  Understand pagination and rate limits.
6.  Confirm which countries and job fields are supported.

## Step 9.2 --- Store credentials safely

Use backend environment variables, not frontend code or committed source
files.

Example names:

``` text
ADZUNA_APP_ID=
ADZUNA_APP_KEY=
```

Use `.env.example` with empty placeholders. Keep the real `.env`
private.

## Step 9.3 --- Implement the provider connector

The connector should:

1.  Accept role, location and filters.
2.  Construct the provider request.
3.  Authenticate using approved credentials.
4.  Handle timeouts and HTTP errors.
5.  Parse the response.
6.  Map fields to the common schema.
7.  Return a list of validated job records.

## Step 9.4 --- Test the connector independently

Test:

-   A search with results.
-   A search with no results.
-   Invalid credentials.
-   Network timeout.
-   Rate limit response.
-   Missing salary or company data.
-   Missing or malformed job link.

**Completion test:** A real permitted provider returns jobs and the
application can store them.

------------------------------------------------------------------------

# 14. Phase 10 --- Normalize, clean and deduplicate jobs

**Goal:** Make records from different providers consistent.

## Step 10.1 --- Normalize values

Examples:

-   Trim extra whitespace.
-   Standardize location formatting where possible.
-   Standardize employment type labels.
-   Convert dates to a consistent timezone-aware format.
-   Store currency explicitly.
-   Keep unavailable values null.

Do not convert an unknown salary into zero. Zero and unknown mean
different things.

## Step 10.2 --- Deduplicate records

Use multiple signals:

1.  Provider job ID within the provider.
2.  Normalized URL.
3.  Company + title + location.
4.  Similar descriptions where appropriate.

Create a content hash for change detection if useful.

Do not merge two jobs just because their titles match. If two sources
advertise the same vacancy, preserve all useful source URLs and source
records.

## Step 10.3 --- Refresh stale jobs

Store collection and last-checked timestamps. Define a refresh policy
appropriate to source permissions and rate limits.

If a job is no longer available, mark it as stale or unavailable rather
than silently pretending it is still open.

**Completion test:** Repeated imports do not create unnecessary
duplicates, and source information remains traceable.

------------------------------------------------------------------------

# 15. Phase 11 --- Search preferences and job discovery

**Goal:** Search jobs based on the user's preferences and candidate
profile.

## Step 11.1 --- Create search preferences

Possible fields:

-   Target roles.
-   Preferred locations.
-   Remote/hybrid/on-site.
-   Experience range.
-   Employment type.
-   Keywords.
-   Optional salary range.

Let users change these preferences independently of the resume.

## Step 11.2 --- Build the search service

The search service should:

1.  Receive user preferences.
2.  Select enabled connectors.
3.  Send appropriate search requests to providers.
4.  Run independent requests concurrently where safe and permitted.
5.  Handle each source's result or error.
6.  Normalize results.
7.  Deduplicate records.
8.  Save or update job records.
9.  Return a combined result.

## Step 11.3 --- Add filters and pagination

The API should support filters and pagination so the frontend does not
need to download every record at once.

Example query parameters:

``` text
GET /api/jobs?role=data-analyst&location=India&page=1&page_size=20
```

Use backend validation and safe query construction.

**Completion test:** The user can search and filter combined jobs from
available connectors.

------------------------------------------------------------------------

# 16. Phase 12 --- Skill extraction and job understanding

**Goal:** Understand the skills and requirements mentioned in job
descriptions.

## Step 12.1 --- Extract skills from candidate profile

Create a normalized skill list.

Examples:

-   `python` → Python
-   `postgres` → PostgreSQL
-   `ml` → Machine Learning

Maintain a skill dictionary or taxonomy. Avoid assuming two terms are
identical without a defensible mapping.

## Step 12.2 --- Extract skills from job descriptions

Use a combination of:

-   Skill dictionaries.
-   spaCy patterns.
-   Named-entity or phrase extraction.
-   LLM-assisted structured extraction where necessary.

Store the extracted skills and whether they are marked required or
preferred if the description supports that distinction.

## Step 12.3 --- Preserve evidence

For each extracted requirement, retain the sentence or text segment that
supports it when practical.

This will help the explanation system show why it considers a skill
required.

## Step 12.4 --- Identify hard requirements

Some jobs state requirements such as:

-   Mandatory license.
-   Work authorization.
-   Minimum years of experience.
-   Specific degree.
-   Location or shift requirement.

Treat clearly mandatory requirements separately from preferred skills.
Do not infer a candidate's eligibility if the resume does not provide
enough evidence.

**Completion test:** Candidate skills and job requirements can be
extracted, normalized and inspected.

------------------------------------------------------------------------

# 17. Phase 13 --- Embeddings and semantic search

**Goal:** Compare text by meaning, not only exact keywords.

## Step 13.1 --- Understand embeddings

An embedding is a list of numbers representing text. A
sentence-transformer model creates an embedding for a resume section or
job description.

Texts with related meanings may have vectors that are close together.

## Step 13.2 --- Select a model

Choose a Sentence Transformers model based on:

-   Language support.
-   Model size.
-   Inference speed.
-   Quality on a small test set.
-   License and deployment constraints.

Do not select a model only because it is popular.

## Step 13.3 --- Create embeddings

Generate embeddings for:

-   Candidate summary.
-   Candidate skills and projects.
-   Job title and summary.
-   Job requirements.
-   Job description, potentially split into sections.

Avoid embedding unnecessarily long text as one unstructured block. Use
sensible text sections and preserve their relationship to the original
job.

## Step 13.4 --- Compare vectors

Cosine similarity is one common measure:

``` text
cosine similarity =
(dot product of vectors) /
(product of their magnitudes)
```

A higher similarity indicates more similar vector direction. It is not a
probability that the candidate will be hired or a guarantee of
eligibility.

## Step 13.5 --- Store vectors

Initially, embeddings can be generated in application code for a small
dataset. When database-backed semantic retrieval is needed, use pgvector
with PostgreSQL.

Store the model name/version so embeddings can be regenerated when the
model changes.

**Completion test:** Given a resume and several job descriptions, the
system can retrieve semantically related jobs and show the similarity
measure.

------------------------------------------------------------------------

# 18. Phase 14 --- Job-match scoring and ranking

**Goal:** Rank jobs using transparent, testable logic.

## Step 14.1 --- Start with a baseline

An illustrative starting formula:

``` text
Overall score =
    0.35 * skills score
  + 0.30 * semantic score
  + 0.15 * experience fit
  + 0.10 * education fit
  + 0.10 * preference fit
```

These weights are provisional. They must be evaluated and tuned using
reviewed examples.

## Step 14.2 --- Calculate each component

### Skills score

Compare required and preferred job skills with confirmed candidate
skills. Consider the importance of required skills separately from
preferred skills.

### Semantic score

Compare relevant candidate and job embeddings.

### Experience fit

Compare stated experience requirements with confirmed candidate
experience. If either side is unknown, represent uncertainty rather than
assuming a match.

### Education fit

Compare education requirements only when stated. Avoid unfairly
penalizing candidates when education is not required.

### Preference fit

Compare role, location, remote preference and employment type with the
user's selections.

## Step 14.3 --- Separate hard filters from soft scores

A hard filter can remove a job when a user explicitly requires a
condition, such as a specific location or employment type.

A soft score ranks jobs that remain.

Do not let a high semantic score hide a clearly unmet mandatory
requirement.

## Step 14.4 --- Explain component scores

For each job, store:

-   Overall score.
-   Skill score.
-   Semantic score.
-   Experience fit.
-   Education fit.
-   Preference fit.
-   Missing information.
-   Reasons for ranking.

## Step 14.5 --- Evaluate ranking

Create a manually reviewed dataset of resume-job pairs labelled as
relevant, partially relevant or not relevant.

Use ranking metrics such as Precision@K, Recall@K, MRR or NDCG@K where
suitable.

Only later consider learning-to-rank models, once enough reliable
feedback data exists.

**Completion test:** The same input produces consistent scores, and the
user can see why a job ranks highly or poorly.

------------------------------------------------------------------------

# 19. Phase 15 --- LLM explanations and grounded recommendations

**Goal:** Explain results in clear language without inventing facts.

## Step 19.1 --- Define what the LLM is allowed to do

Good uses:

-   Explain matching skills.
-   Summarize job requirements.
-   Explain missing requirements.
-   Suggest learning topics.
-   Convert technical findings into simple language.

Do not use the LLM to invent jobs, provider details, salary figures,
employer policies or hiring outcomes.

## Step 19.2 --- Give the LLM structured evidence

Provide:

-   Confirmed candidate profile fields.
-   Actual job description.
-   Extracted job requirements.
-   Deterministic score components.
-   Unknown or missing information.

Ask it to explain only what is supported by this evidence.

## Step 19.3 --- Validate the response

Use a structured response model, for example:

``` json
{
  "match_summary": "The candidate has several relevant technical skills.",
  "matching_requirements": ["Python", "SQL"],
  "missing_requirements": ["Power BI"],
  "uncertain_requirements": ["Two years of experience"],
  "learning_suggestions": ["Power BI fundamentals"]
}
```

Validate that every stated match or gap is supported by the underlying
profile or job description.

## Step 19.4 --- Handle model failures

If the LLM is unavailable:

-   Still display the job and deterministic match score.
-   Show a message that the explanation is temporarily unavailable.
-   Allow retry.
-   Do not block core job search because an explanation service failed.

## Step 19.5 --- Add RAG only where useful

RAG means retrieving relevant source text and giving it to the model as
evidence.

For example, retrieve the exact job requirement and the relevant resume
section before asking for an explanation.

For a small system, direct retrieval from PostgreSQL may be sufficient.
A separate vector retrieval pipeline is useful when the knowledge
collection grows or semantic retrieval is required.

**Completion test:** Explanations accurately refer to supplied job and
profile evidence and gracefully handle missing information.

------------------------------------------------------------------------

# 20. Phase 16 --- LangGraph workflow

**Goal:** Coordinate the full multi-step process.

## Step 20.1 --- Understand why LangGraph is used

Normal Python functions are enough for simple sequential tasks.
LangGraph becomes useful when the workflow needs:

-   Shared state.
-   Conditional branches.
-   Retry paths.
-   Checkpointing.
-   Human approval.
-   Multi-step tool use.

Do not add LangGraph merely to call one Python function.

## Step 20.2 --- Define workflow state

Possible state fields:

``` text
user_id
resume_id
candidate_profile
search_preferences
source_results
normalized_jobs
matching_results
explanations
errors
```

Use typed state definitions and avoid storing unnecessary sensitive
information in checkpoints.

## Step 20.3 --- Create graph nodes

Potential nodes:

1.  Load candidate profile.
2.  Validate search preferences.
3.  Search job sources.
4.  Normalize job results.
5.  Deduplicate jobs.
6.  Match jobs.
7.  Rank jobs.
8.  Generate explanations.
9.  Save results.
10. Return results.

## Step 20.4 --- Add conditional paths

Examples:

-   If the profile is missing, ask the user to upload a resume.
-   If no jobs are found, suggest broadening filters.
-   If one source fails, continue with other sources.
-   If an explanation fails, return the match score without it.
-   If a result needs user confirmation, pause for approval.

## Step 20.5 --- Add persistence carefully

LangGraph checkpointing can resume workflows. Use a suitable persistent
checkpointer for production and scope state to the correct user. Review
what data is retained and for how long.

**Completion test:** The workflow can complete, handle a provider
failure and return partial results without crashing the entire search.

------------------------------------------------------------------------

# 21. Phase 17 --- MCP integration

**Goal:** Expose selected application capabilities through a standard
tool protocol.

## Step 21.1 --- Understand the difference

-   FastAPI: application HTTP endpoints.
-   LangGraph: workflow orchestration.
-   MCP: standard protocol for compatible clients to discover and use
    tools/resources/prompts.

They have different responsibilities.

## Step 21.2 --- Select useful MCP tools

Possible tools:

-   `search_jobs`
-   `get_job_details`
-   `get_candidate_profile`
-   `get_saved_jobs`
-   `search_learning_resources`

Only expose tools that have a clear use.

## Step 21.3 --- Implement an MCP server

Use the official Python MCP SDK and its current documentation.

The server should:

1.  Define tools with clear names and descriptions.
2.  Define input schemas.
3.  Validate arguments.
4.  Call the existing application service functions.
5.  Return structured results.
6.  Handle failures.
7.  Enforce authentication and authorization appropriate to the
    deployment.

Avoid duplicating job-search logic in the MCP server. It should call the
same service layer that FastAPI uses.

## Step 21.4 --- Connect and test an MCP client

Use a compatible MCP client or agent integration to discover and invoke
the tools.

Test:

-   Valid calls.
-   Missing arguments.
-   Invalid inputs.
-   Unauthorized access.
-   Provider errors.
-   Large responses.

MCP is an integration capability, not a source of job data by itself.

**Completion test:** A compatible MCP client can call selected
job-search tools and receive validated results.

------------------------------------------------------------------------

# 22. Phase 18 --- Job results dashboard

**Goal:** Present useful job results clearly.

## Step 22.1 --- Create a job card

Each card should show:

-   Job title.
-   Company.
-   Location.
-   Source.
-   Posted date, if known.
-   Salary, if known.
-   Match score.
-   A short reason for the match.
-   Original job link.
-   Save button.

## Step 22.2 --- Add filters

Possible filters:

-   Job title.
-   Location.
-   Experience.
-   Remote/hybrid/on-site.
-   Employment type.
-   Source.
-   Match-score range.
-   Posting date.

## Step 22.3 --- Add sorting

Options:

-   Best match.
-   Newest.
-   Company.
-   Location.

Do not label a job as newest unless the source provides a trustworthy
posting date.

## Step 22.4 --- Add result states

Show:

-   Loading indicator.
-   No jobs found.
-   Some sources unavailable.
-   Search completed with partial results.
-   Expired listing.
-   Error with retry option.

## Step 22.5 --- Link to the original source

The application should preserve the original job URL. Users should be
able to inspect the original listing and apply on the provider's
website.

**Completion test:** A user can find, filter, sort and open a job
listing.

------------------------------------------------------------------------

# 23. Phase 19 --- Saved jobs and application tracking

**Goal:** Help users manage their job search after discovery.

## Step 23.1 --- Save jobs

A user can save or unsave a job. Prevent duplicate saved-job records for
the same user and job.

## Step 23.2 --- Create application statuses

Possible statuses:

-   Interested.
-   Saved.
-   Applied.
-   Assessment.
-   Interview.
-   Offer.
-   Rejected.
-   Withdrawn.

Let the user update status manually.

## Step 23.3 --- Add notes and dates

Allow the user to record:

-   Application date.
-   Interview date.
-   Follow-up date.
-   Personal notes.

Do not expose one user's application records to another user.

## Step 23.4 --- Add dashboard analytics

Possible statistics:

-   Number of saved jobs.
-   Number of applications.
-   Applications by status.
-   Jobs discovered over time.
-   Most common missing skills.

**Completion test:** A user can save a job, change its status and see
the updated tracker after signing in again.

------------------------------------------------------------------------

# 24. Phase 20 --- Notifications and scheduled searches

**Goal:** Optionally discover new jobs without requiring the user to
click search each time.

## Step 24.1 --- Start with manual search

First make manual search reliable. Do not build scheduling before the
search pipeline is stable.

## Step 24.2 --- Add a scheduled task

A scheduler can run searches for users who enable alerts.

Possible flow:

``` text
Scheduled time
      |
Load users with alerts enabled
      |
Load their search preferences
      |
Search permitted job sources
      |
Normalize and deduplicate
      |
Find newly discovered jobs
      |
Calculate match scores
      |
Send notification if appropriate
```

## Step 24.3 --- Background processing

For a small initial system, a simple scheduler may be enough. For larger
or more reliable workloads, use Celery with Redis or another suitable
queue and scheduler.

Use idempotent jobs so repeating a scheduled task does not create
duplicate records or repeated notifications unnecessarily.

## Step 24.4 --- Email notifications

Only send alerts to users who opt in. Provide notification preferences
and an unsubscribe/disable control.

**Completion test:** An opted-in test user receives one appropriate
alert for a newly discovered matching job.

------------------------------------------------------------------------

# 25. Phase 21 --- Testing and evaluation

**Goal:** Verify that the system works and that AI results are useful.

## Step 25.1 --- Unit tests

Test individual functions:

-   Resume text extraction.
-   Text cleanup.
-   Skill normalization.
-   Job normalization.
-   Duplicate detection.
-   Match-score calculation.
-   Preference filtering.

## Step 25.2 --- API tests

Use Pytest and FastAPI's testing support to test:

-   Resume upload.
-   Profile retrieval and update.
-   Job search.
-   Job listing filters.
-   Save and unsave job.
-   Application status update.
-   Authentication and authorization.

## Step 25.3 --- Integration tests

Test complete paths:

-   Upload a resume → extract profile → save profile.
-   Search provider → normalize results → save jobs.
-   Load profile + jobs → score matches → return results.
-   Save job → update application → reload tracker.

Use mocked provider responses for repeatable tests. Do not depend on a
live external API for every automated test.

## Step 25.4 --- AI evaluation

  -----------------------------------------------------------------------
  Component                           Evaluation
  ----------------------------------- -----------------------------------
  Resume extraction                   Field-level precision, recall and
                                      F1

  Skill extraction                    Precision, recall and F1

  Job retrieval                       Precision@K and Recall@K

  Ranking                             MRR and NDCG@K

  Explanation                         Evidence support and factual
                                      correctness

  API                                 Response time and error rate

  Provider integration                Success rate, rate-limit behavior
                                      and data quality
  -----------------------------------------------------------------------

Create a manually reviewed test dataset. A model saying it is confident
does not prove its answer is correct.

## Step 25.5 --- Test difficult cases

-   Resume has no selectable PDF text.
-   Resume contains unusual formatting.
-   Resume is missing experience.
-   Job description is incomplete.
-   Provider returns no salary.
-   Provider returns the same job more than once.
-   Provider becomes unavailable.
-   LLM returns invalid structured output.
-   Database connection fails.
-   User tries to access another user's resume.

**Completion test:** Important features have automated tests and known
failure cases have safe behavior.

------------------------------------------------------------------------

# 26. Phase 22 --- Security, privacy and reliability

**Goal:** Protect user information and keep the application dependable.

## 26.1 --- Authentication

Use a well-reviewed authentication approach. Passwords must be securely
hashed; never store plain-text passwords.

Use secure session or token handling. Apply authorization checks on
every user-owned resource.

## 26.2 --- Resume privacy

-   Store resumes privately.
-   Restrict access to their owner.
-   Limit file size and accepted formats.
-   Use safe filenames and storage keys.
-   Do not put resume text in ordinary logs.
-   Provide deletion of files and related extracted data.
-   Set a retention policy.
-   Avoid sending unnecessary personal data to external LLM services.
-   Review provider data-retention and privacy terms.

## 26.3 --- Secrets management

Store API credentials in environment variables or a secrets manager.
Never commit real `.env` files or expose provider credentials in React.

## 26.4 --- Provider reliability

For external sources:

-   Set request timeouts.
-   Respect rate limits.
-   Retry only when appropriate.
-   Use backoff for temporary errors.
-   Cache where permitted.
-   Record source failures.
-   Continue with successful sources when one source fails.

## 26.5 --- AI reliability

-   Validate structured output.
-   Keep evidence for extracted requirements.
-   Separate unknown from false.
-   Do not let generated explanations change deterministic scores.
-   Show uncertainty when resume or job information is incomplete.

**Completion test:** Users can only access their own data, secrets are
protected, and one failed provider does not bring down the whole
application.

------------------------------------------------------------------------

# 27. Phase 23 --- Docker and deployment

**Goal:** Run the application outside the development computer.

## Step 27.1 --- Prepare Docker

Docker packages an application and its dependencies into containers.
This makes local and deployment environments more consistent.

Potential services:

-   Frontend.
-   FastAPI backend.
-   PostgreSQL.
-   Redis, if needed.
-   Background worker, if using Celery.

## Step 27.2 --- Create a Dockerfile

Create a backend Dockerfile that:

1.  Starts from a suitable Python image.
2.  Installs system dependencies if required.
3.  Installs pinned Python packages.
4.  Copies application source.
5.  Exposes the application port.
6.  Starts the ASGI server.

Create a separate frontend build/deployment setup appropriate to the
selected hosting model.

## Step 27.3 --- Use Docker Compose locally

Docker Compose can start several dependent services together. Keep
secrets out of committed Compose files and use environment
configuration.

## Step 27.4 --- Choose hosting

Choose a host based on:

-   Budget.
-   Region.
-   PostgreSQL support.
-   Private file storage.
-   Background worker support.
-   Environment variable management.
-   Logging and monitoring.
-   Data protection requirements.

## Step 27.5 --- Configure production

Before deployment:

-   Set production CORS origins.
-   Use HTTPS.
-   Configure secure cookies or token handling.
-   Run database migrations.
-   Configure private file storage.
-   Set resource and request limits.
-   Configure logs and error monitoring.
-   Back up the database.
-   Test account deletion and recovery processes.

**Completion test:** A test user can use the deployed application,
upload a resume, search jobs and retrieve saved records.

------------------------------------------------------------------------

# 28. Phase 24 --- Integrate the existing job-collection project (LAST)

**This phase must happen only after the new AI Job Search Agent is
otherwise implemented, tested and working.**

The existing project is a separate application that already collects or
stores job listings. It should become one additional job source, not the
foundation of the new application.

## Step 28.1 --- Inspect the existing project

At the time of integration, inspect:

-   Programming language and framework.
-   Database type.
-   Job table or data structure.
-   Available API endpoints.
-   How jobs are collected.
-   Whether records include source, title, company, location,
    description and original URL.
-   Whether the project has authentication or access restrictions.

## Step 28.2 --- Choose the integration method

Use the safest supported option:

### Option A --- Existing project exposes an API

Build a connector that calls the API with authorized credentials and
maps the response into the common job schema.

### Option B --- Existing project uses a database

Prefer a documented, read-only integration method or a controlled export
process. Avoid directly changing the old project's tables.

### Option C --- Existing project exports files

Import a controlled CSV or JSON export, validate the fields and map them
to the common schema.

The correct choice depends on the actual existing project. Do not assume
its database or API structure before inspecting it.

## Step 28.3 --- Create the connector

Possible target file:

``` text
backend/app/job_sources/existing_job_app.py
```

Its responsibility is to:

1.  Read data using the selected approved interface.
2.  Validate the returned records.
3.  Map records into the common job schema.
4.  Preserve the original source and job link.
5.  Deduplicate records.
6.  Save or update jobs.
7.  Report import errors.

## Step 28.4 --- Test the integration

Check:

-   Old records import correctly.
-   New records import correctly.
-   Repeated imports do not create duplicates.
-   Missing fields are handled safely.
-   Original links remain intact.
-   The old project continues working.
-   Failure to reach the old project does not break other providers.

**Completion test:** The new application can search jobs from its
existing providers and the user's old job-collection application through
one common pipeline.

------------------------------------------------------------------------

# 29. Suggested final folder structure

This is a target structure, not a requirement to create all files
immediately.

``` text
AI_Job_Search_Agent/
|
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |-- pages/
|   |   |-- services/
|   |   |-- hooks/
|   |   `-- styles/
|   |-- public/
|   `-- package.json
|
|-- backend/
|   |-- app/
|   |   |-- main.py
|   |   |
|   |   |-- api/
|   |   |   |-- auth.py
|   |   |   |-- resumes.py
|   |   |   |-- profiles.py
|   |   |   |-- jobs.py
|   |   |   |-- applications.py
|   |   |   `-- analytics.py
|   |   |
|   |   |-- core/
|   |   |   |-- config.py
|   |   |   |-- security.py
|   |   |   `-- logging.py
|   |   |
|   |   |-- services/
|   |   |   |-- resume_parser.py
|   |   |   |-- profile_extractor.py
|   |   |   |-- job_search.py
|   |   |   |-- job_normalizer.py
|   |   |   |-- deduplication.py
|   |   |   `-- job_matcher.py
|   |   |
|   |   |-- job_sources/
|   |   |   |-- base.py
|   |   |   |-- adzuna.py
|   |   |   |-- linkedin.py
|   |   |   |-- naukri.py
|   |   |   |-- indeed.py
|   |   |   `-- existing_job_app.py
|   |   |
|   |   |-- agents/
|   |   |   |-- graph.py
|   |   |   |-- state.py
|   |   |   `-- nodes.py
|   |   |
|   |   |-- mcp_servers/
|   |   |   `-- job_server.py
|   |   |
|   |   |-- ml/
|   |   |   |-- embeddings.py
|   |   |   |-- ranking.py
|   |   |   `-- evaluation.py
|   |   |
|   |   |-- database/
|   |   |   |-- connection.py
|   |   |   |-- models.py
|   |   |   `-- repositories.py
|   |   |
|   |   `-- schemas/
|   |
|   |-- migrations/
|   |-- tests/
|   `-- requirements.txt
|
|-- docs/
|   |-- requirements.md
|   |-- architecture.md
|   |-- database_design.md
|   |-- api_design.md
|   |-- agent_workflow.md
|   `-- current_project_review.md
|
|-- data/
|-- .env.example
|-- .gitignore
|-- Dockerfile
|-- docker-compose.yml
`-- README.md
```

Do not commit uploaded resumes, real user data, API keys, virtual
environments or generated private files.

------------------------------------------------------------------------

# 30. Environment variables

Create a local `.env` file and keep it out of Git. Commit only
`.env.example` with empty or safe placeholder values.

Example:

``` text
APP_ENV=development
APP_NAME=AI Job Search Agent

DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/job_agent

SECRET_KEY=replace_with_secure_random_value
FRONTEND_ORIGIN=http://localhost:5173

ADZUNA_APP_ID=
ADZUNA_APP_KEY=

LLM_API_KEY=
LLM_MODEL=

UPLOAD_DIRECTORY=private_uploads
MAX_UPLOAD_SIZE_MB=10
```

The exact variable names depend on implementation. Never place backend
API secrets in React environment variables that are exposed to the
browser.

------------------------------------------------------------------------

# 31. Development checklist and completion criteria

Use this checklist as the project progresses.

## Planning

-   [ ] Current code reviewed.
-   [ ] Product requirements documented.
-   [ ] User journey defined.
-   [ ] Screens planned.
-   [ ] Database entities planned.
-   [ ] API endpoints planned.
-   [ ] Job-source access reviewed.

## Foundation

-   [ ] Python environment works.
-   [ ] React starts locally.
-   [ ] FastAPI starts locally.
-   [ ] Health endpoint works.
-   [ ] PostgreSQL connection works.
-   [ ] Database migrations work.

## Resume

-   [ ] PDF upload works.
-   [ ] DOCX upload works.
-   [ ] Invalid files are rejected.
-   [ ] Text extraction works.
-   [ ] Structured profile extraction works.
-   [ ] Profile validation works.
-   [ ] User can edit the profile.
-   [ ] Profile is saved.

## Job sources

-   [ ] Common connector interface exists.
-   [ ] First authorized provider works.
-   [ ] Provider failures are handled.
-   [ ] Common job schema is enforced.
-   [ ] Job records are saved.
-   [ ] Duplicate detection works.
-   [ ] Original job links are preserved.

## Matching

-   [ ] Candidate skills are normalized.
-   [ ] Job requirements are extracted.
-   [ ] Baseline scoring works.
-   [ ] Semantic embeddings work.
-   [ ] Ranking can be evaluated.
-   [ ] Explanations are grounded in evidence.

## Application features

-   [ ] Dashboard works.
-   [ ] Filters work.
-   [ ] Sorting works.
-   [ ] Saved jobs work.
-   [ ] Application tracker works.
-   [ ] User access is isolated.

## Advanced AI

-   [ ] LangGraph workflow works.
-   [ ] Failure paths work.
-   [ ] MCP tools are documented and tested.
-   [ ] RAG is added only where useful.
-   [ ] AI output is validated.

## Production

-   [ ] Automated tests pass.
-   [ ] Secrets are protected.
-   [ ] Resume files are private.
-   [ ] Deletion process works.
-   [ ] Docker build works.
-   [ ] Deployment works.
-   [ ] Monitoring and backups are configured.

## Final integration

-   [ ] Existing job-collection project inspected.
-   [ ] Integration method selected.
-   [ ] Dedicated connector implemented.
-   [ ] Existing data normalized.
-   [ ] Duplicate handling tested.
-   [ ] Both applications remain functional.

------------------------------------------------------------------------

# 32. Learning plan and interview explanation

This project can help develop skills across several areas of Data
Science and AI.

  -----------------------------------------------------------------------
  Learning area                       What you will learn by building
  ----------------------------------- -----------------------------------
  Python                              Modules, functions, classes,
                                      exceptions and async programming

  Backend                             REST APIs, request validation and
                                      application architecture

  Databases                           SQL, relationships, indexes and
                                      migrations

  Data engineering                    Collection, cleaning, normalization
                                      and deduplication

  NLP                                 Text processing, entity and skill
                                      extraction

  Machine Learning                    Feature engineering, ranking and
                                      evaluation

  Deep Learning                       Embeddings and transformer models

  Generative AI                       Prompt design, structured outputs
                                      and grounded explanations

  RAG                                 Retrieval and evidence-based
                                      generation

  Agentic AI                          State, tools, workflow decisions
                                      and conditional execution

  MCP                                 Standardized tool integration

  Frontend                            React components, forms, API calls
                                      and state

  Deployment                          Docker, environment configuration
                                      and production operations

  Software engineering                Git, tests, modular design and
                                      debugging
  -----------------------------------------------------------------------

## How to explain this project in an interview

A concise explanation:

"I am developing an AI-powered job-search application that takes a
user's resume, extracts a structured candidate profile and searches
multiple authorized job sources. I normalize and deduplicate the
collected job data, then use skill-based matching and semantic
embeddings to rank vacancies. FastAPI manages backend APIs, PostgreSQL
stores application data, and React provides the interface. I use LLMs
for structured language tasks and evidence-based explanations, while
LangGraph coordinates multi-step workflows. MCP can expose selected
capabilities as standardized tools. The system also supports saved jobs
and application tracking. I am building it in phases, with an additional
connector for my existing job-collection application planned as the
final integration."

------------------------------------------------------------------------

# 33. Recommended build order at a glance

Do not attempt to implement everything at once.

``` text
1. Inspect existing code and plan requirements
                    |
                    v
2. Set up Python, React and FastAPI
                    |
                    v
3. Connect PostgreSQL
                    |
                    v
4. Build resume upload
                    |
                    v
5. Parse resume and create candidate profile
                    |
                    v
6. Build job connector framework
                    |
                    v
7. Integrate first authorized job source
                    |
                    v
8. Normalize, deduplicate and store jobs
                    |
                    v
9. Build search and filtering
                    |
                    v
10. Implement skill matching and scoring
                    |
                    v
11. Add embeddings and semantic retrieval
                    |
                    v
12. Add grounded LLM explanations
                    |
                    v
13. Add LangGraph workflow
                    |
                    v
14. Add MCP integrations
                    |
                    v
15. Build saved jobs and application tracking
                    |
                    v
16. Add optional notifications
                    |
                    v
17. Test, secure and deploy
                    |
                    v
18. Integrate existing job-collection project
                    |
                    v
                   DONE
```

## Final development principle

Build one working feature at a time. For every technology, be able to
answer:

1.  What problem does it solve?
2.  Why did this project need it?
3.  Where does it fit in the architecture?
4.  What data does it receive?
5.  What does it return?
6.  How do we test whether it works?
7.  What happens if it fails?

The goal is not simply to create a project containing many AI
technologies. The goal is to create a reliable, useful application and
understand every important technical decision behind it.
