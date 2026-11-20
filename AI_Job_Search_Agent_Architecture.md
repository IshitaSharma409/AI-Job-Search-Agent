# AI Job Search Agent

## System Architecture and Technical Plan

**Project type:** AI-powered, multi-source job discovery and
resume-based job matching application\
**Primary goal:** Let users upload a resume, discover relevant jobs from
multiple permitted sources, understand why each job matches, and manage
their applications in one place.

------------------------------------------------------------------------

## 1. Project vision

The application will:

1.  Accept a user's resume in PDF or DOCX format.
2.  Extract relevant information such as skills, education, experience,
    projects and certifications.
3.  Let the user review and correct the extracted profile.
4.  Search for vacancies from multiple job sources.
5.  Convert results from different sources into one common job format.
6.  Remove duplicate listings and retain the original source and
    application URL.
7.  Compare each job with the candidate profile.
8.  Rank jobs and explain the match and missing requirements.
9.  Recommend skills or learning resources where useful.
10. Let users save jobs and track application progress.

**Important product principle:** The application must show real,
traceable job listings. An LLM must not invent vacancies, employers,
salaries, locations or application links.

------------------------------------------------------------------------

## 2. Job sources and integration strategy

The system should be designed to support multiple job providers through
separate connectors.

Potential sources:

-   LinkedIn
-   Naukri
-   Indeed
-   Adzuna
-   Company career pages
-   Other job APIs or approved feeds

### Access and compliance

Not every job platform offers an open API or permits automated
collection. Before connecting a source, verify its current developer
terms, API availability, partnership requirements, rate limits and
permitted use.

Use official APIs, approved partner integrations, permitted feeds or
other authorized access methods. Do not assume that public website pages
can be scraped freely. If direct access is unavailable, the application
can still support user-provided job links or permitted search-result
links, subject to the source's terms.

Adzuna is a possible initial API integration because it offers
documented job-search API access. LinkedIn and Naukri integrations must
be based on access that is actually approved and available to the
project.

### Connector design

Create one connector per provider. Each connector is responsible for
fetching jobs through that provider's permitted access method and
converting the response into the application's common job format.

Example target structure:

``` text
backend/
  app/
    job_sources/
      base.py
      adzuna.py
      linkedin.py
      naukri.py
      indeed.py
      company_careers.py
```

A connector should return a normalized record such as:

``` json
{
  "title": "Data Analyst",
  "company": "Example Company",
  "location": "India",
  "employment_type": "Full-time",
  "experience_required": "0-2 years",
  "salary_min": null,
  "salary_max": null,
  "currency": "INR",
  "description": "Original job description...",
  "skills": ["Python", "SQL"],
  "source": "Adzuna",
  "source_job_id": "provider-id",
  "job_url": "https://example.com/job",
  "posted_at": null,
  "collected_at": "timestamp"
}
```

Fields that are not provided by a source should remain null or be marked
unavailable. Do not invent missing information.

### Existing job collection application --- final integration

The user has another, already-existing project/application that collects
or stores job listings. This must be added as **one additional source at
the end**, after the new AI Job Search Agent is otherwise implemented,
tested and working.

Do not make this existing application a dependency of the initial build.

At the final integration stage:

1.  Inspect the existing project's code, data format and storage.
2.  Determine whether it exposes an API, database, export file or
    another supported interface.
3.  Prefer a documented API or a controlled data-export/import process.
4.  Create a dedicated connector for that project.
5.  Map its job records to the common job schema.
6.  Handle duplicate detection and source attribution.
7.  Test the connector without disrupting either application.

The exact integration method cannot be chosen until the existing
project's architecture is inspected.

------------------------------------------------------------------------

## 3. High-level system architecture

``` text
                         USER
                           |
                           v
                 REACT FRONTEND
       Resume upload | Search | Results | Tracking
                           |
                           v
                    FASTAPI BACKEND
       Authentication | APIs | Validation | Services
                           |
                           v
                  APPLICATION WORKFLOW
                           |
             +-------------+-------------+
             |                           |
             v                           v
       RESUME PIPELINE              JOB DISCOVERY
       PDF/DOCX parsing             Source connectors
       Text extraction              Provider APIs/feeds
       Profile extraction           Search preferences
             |                           |
             v                           v
       CANDIDATE PROFILE          NORMALIZED JOB DATA
             |                           |
             +-------------+-------------+
                           |
                           v
                  DATA PROCESSING
       Cleaning | Standardization | Deduplication
                           |
                           v
                   JOB MATCHING ENGINE
       Skill matching | Semantic similarity | Ranking
                           |
                           v
                 EXPLANATION / CAREER HELP
       Match reasons | Missing skills | Recommendations
                           |
                           v
                    RESULTS DASHBOARD
       Relevant jobs | Original links | Saved jobs
                           |
                           v
                    POSTGRESQL
       Users | Profiles | Jobs | Scores | Applications
```

The architecture is logical: it describes responsibilities and
connections. It does not mean every box must be a separate server or
microservice. Begin with a modular monolith (one deployable backend with
well-separated modules) and split services only if scale or operational
needs justify it.

------------------------------------------------------------------------

## 4. Technology stack: what, where and why

  ------------------------------------------------------------------------
  Layer             Recommended       What it does      Why it is useful
                    technology                          
  ----------------- ----------------- ----------------- ------------------
  Frontend          React             Builds the web    Flexible,
                                      interface         interactive
                                                        dashboard

  UI styling        Tailwind CSS      Styles interface  Consistent
                                      components        responsive design

  Backend           FastAPI           Receives requests Python-friendly,
                                      and exposes APIs  validation and API
                                                        documentation

  Language          Python            Main application  Strong AI, data
                                      logic             and ML ecosystem

  Resume parsing    PyMuPDF,          Reads PDF and     Extracts resume
                    python-docx       DOCX files        text

  Data validation   Pydantic          Checks structured Prevents malformed
                                      input and output  data

  NLP               spaCy             Extracts entities Useful for skills
                                      and processes     and information
                                      text              extraction

  LLM               Groq-hosted model Extracts          Handles language
                    or another        structured        understanding and
                    compatible        information and   generation
                    provider          writes            
                                      explanations      

  Embeddings        Sentence          Converts text     Enables
                    Transformers      into vectors      meaning-based
                                                        comparison

  ML                Scikit-learn      Builds scoring    Baseline models
                                      and ranking       and evaluation
                                      models            

  Workflow          LangGraph         Coordinates       State, conditional
  orchestration                       multi-step AI     paths and
                                      workflows         controlled agent
                                                        workflows

  Tool protocol     MCP               Standardizes      Reusable
                                      access to tools   integrations for
                                      and resources     compatible AI
                                                        clients

  Relational        PostgreSQL        Stores            Reliable
  database                            application       structured storage
                                      records           

  Vector search     pgvector          Stores/searches   Combines
                                      embeddings in     relational and
                                      PostgreSQL        vector data

  ORM               SQLAlchemy        Maps Python       Organizes database
                                      objects to        operations
                                      database tables   

  Background jobs   FastAPI           Runs longer tasks Avoids making
                    BackgroundTasks   outside the       users wait for
                    initially;        request cycle     lengthy searches
                    Celery + Redis                      
                    later                               

  Testing           Pytest            Tests functions   Finds errors and
                                      and APIs          protects changes

  Containers        Docker            Packages app and  More consistent
                                      dependencies      deployment

  Version control   Git and GitHub    Tracks code       Collaboration and
                                      changes           project history
  ------------------------------------------------------------------------

### 4.1 React --- frontend

The frontend is what the user sees and interacts with.

It will contain:

-   Registration and login screens.
-   Resume upload page.
-   Candidate profile review.
-   Job search preferences.
-   Job recommendation cards.
-   Match score and explanation.
-   Saved jobs and application tracker.

React does not perform the core resume analysis or matching. It sends
requests to the backend and displays the responses.

### 4.2 FastAPI --- backend

FastAPI is the Python web framework that connects the frontend to
application logic.

Example flow:

1.  A user clicks **Upload Resume** in React.
2.  React sends the file to FastAPI.
3.  FastAPI checks the file type and size.
4.  The resume service extracts and processes the text.
5.  FastAPI returns a processing result or status to React.

FastAPI will expose endpoints such as:

  Method and endpoint               Purpose
  --------------------------------- ----------------------------------
  `POST /api/resumes`               Upload a resume
  `GET /api/resumes/{id}/profile`   Get extracted candidate profile
  `PUT /api/resumes/{id}/profile`   Correct/update candidate profile
  `POST /api/jobs/search`           Start a job search
  `GET /api/jobs`                   Retrieve stored/search results
  `GET /api/jobs/{id}`              Retrieve job details
  `POST /api/jobs/{id}/save`        Save a job
  `POST /api/applications`          Track an application
  `GET /api/analytics`              Retrieve dashboard analytics

### 4.3 Resume parsing and profile extraction

-   **PyMuPDF:** extracts text from text-based PDF resumes.
-   **python-docx:** reads DOCX documents.
-   **spaCy:** helps identify entities and relevant phrases.
-   **LLM:** can convert extracted text into a structured profile.
-   **Pydantic:** validates the structured profile before saving it.

Example candidate profile:

``` json
{
  "skills": ["Python", "SQL", "Machine Learning"],
  "education": ["MSc Data Science"],
  "experience": [],
  "projects": ["AI Job Search Agent"],
  "certifications": []
}
```

The extracted profile must be shown to the user for review. Parsing can
make mistakes, so the system should not silently treat every extracted
fact as correct.

### 4.4 NLP and embeddings

Traditional keyword search looks for exact words. Semantic search
compares meaning.

For example:

-   Resume: "Built predictive models using Python."
-   Job: "Experience developing machine-learning solutions."

The wording differs, but the concepts are related.

Sentence Transformers can convert text into numerical vectors called
embeddings. Cosine similarity can compare these vectors.

Embeddings help find semantically related jobs, but similarity alone
does not prove that a candidate meets every job requirement.

### 4.5 Machine Learning and job ranking

Start with a transparent weighted scoring baseline.

Illustrative initial weights:

  Component                         Initial weight
  ------------------------------- ----------------
  Required and preferred skills                35%
  Semantic similarity                          30%
  Experience fit                               15%
  Education fit                                10%
  Location and user preferences                10%
  Total                                       100%

These weights are starting assumptions, not validated performance
claims. Test them with labelled examples and user feedback.

Keep separate concepts separate:

-   **Similarity score:** how similar the resume and job text are.
-   **Suitability score:** how well the candidate meets the job's
    requirements.
-   **Eligibility checks:** hard requirements such as location, work
    authorization or mandatory experience, where known.

Do not let a high semantic similarity score override an unmet mandatory
requirement.

Later, if sufficient labelled relevance data is collected, evaluate
learning-to-rank models. Scikit-learn can support initial classification
or ranking experiments; more specialized ranking libraries can be
considered if needed.

### 4.6 LLM and RAG

An LLM is useful for language tasks, such as:

-   Converting resume text into a structured profile.
-   Explaining why a job appears relevant.
-   Summarizing job requirements.
-   Suggesting skills to learn.

Retrieval-Augmented Generation (RAG) means retrieving relevant source
information first and giving it to the LLM to support its answer.

Example question: "Why is this job a good match?"

The application retrieves the candidate's profile and the actual job
requirements. The LLM explains the overlap and gaps using those records.

Do not use RAG for every task. SQL queries, deterministic matching rules
and ordinary Python functions are better for many operations.

### 4.7 LangGraph --- workflow coordinator

LangGraph coordinates the steps of an AI workflow.

Possible workflow:

``` text
START
  |
Load candidate profile
  |
Search jobs through available connectors
  |
Normalize and deduplicate jobs
  |
Calculate matching scores
  |
Are results sufficient?
  |                 |
 Yes                No
  |                 |
Explain matches   Broaden search
  |                 |
Save/display      Search again
  |                 |
  +-------> END <---+
```

Start with a single graph and clearly defined nodes. Multiple autonomous
agents are not necessary for the first version.

### 4.8 MCP --- Model Context Protocol

MCP is a standard protocol for connecting compatible AI applications to
external tools, resources and prompts.

In this project, possible MCP tools could include:

-   `search_jobs`
-   `get_job_details`
-   `get_candidate_profile`
-   `search_learning_resources`

MCP does not itself provide access to LinkedIn, Naukri or any other
provider. Each tool still needs a real implementation and authorized
data access.

MCP is not a replacement for FastAPI or LangGraph:

-   FastAPI exposes the application's web APIs.
-   LangGraph coordinates the workflow.
-   MCP standardizes how compatible clients discover and call tools.

Add MCP after the basic job-source functions work. The application can
call ordinary Python functions directly at first, then expose selected
functions through MCP where it provides a real integration benefit.

### 4.9 PostgreSQL and pgvector

PostgreSQL stores structured application data:

-   Users
-   Candidate profiles
-   Resume metadata
-   Job listings
-   Job sources
-   Match scores
-   Saved jobs
-   Applications

pgvector adds vector storage and similarity search to PostgreSQL. This
is a practical starting point because relational data and embeddings can
be managed in one database.

### 4.10 Background processing

Some tasks may take longer than a normal web request, such as searching
several sources or processing many job descriptions.

Start with a simple synchronous flow or FastAPI BackgroundTasks for
lightweight work. For reliable, longer-running queues, consider Celery
with Redis.

Redis can act as a message broker and cache. Celery workers can process
queued jobs independently of the web server.

------------------------------------------------------------------------

## 5. End-to-end application workflow

1.  **Upload resume:** user uploads PDF or DOCX.
2.  **Extract text:** parsing service reads the document.
3.  **Understand profile:** NLP and/or an LLM extract skills, education,
    experience and projects.
4.  **Validate profile:** Pydantic checks the structure; user reviews
    and corrects it.
5.  **Set preferences:** user selects role, location, experience, work
    mode and other filters.
6.  **Discover jobs:** provider connectors query available authorized
    sources.
7.  **Normalize records:** convert each provider's response into the
    common job schema.
8.  **Deduplicate:** identify repeated listings while preserving source
    attribution.
9.  **Store jobs:** save records and source metadata in PostgreSQL.
10. **Match jobs:** compare candidate profile and job requirements.
11. **Rank results:** order jobs by suitability and preferences.
12. **Explain results:** generate evidence-based explanations and skill
    gaps.
13. **Display results:** show job details and the original application
    link.
14. **Track applications:** let the user save jobs and record
    application status.

------------------------------------------------------------------------

## 6. Data flow and common job schema

All source connectors should produce a common format. This prevents the
matching engine from needing separate logic for every provider.

Recommended fields:

  Field                         Meaning
  ----------------------------- -------------------------------------------
  `id`                          Internal database ID
  `source`                      Provider name
  `source_job_id`               Provider's job identifier, if available
  `title`                       Job title
  `company`                     Employer
  `location`                    Job location
  `employment_type`             Full-time, contract, etc.
  `experience_required`         Required experience, if stated
  `salary_min` / `salary_max`   Salary range, if provided
  `currency`                    Currency code
  `description`                 Job description
  `skills`                      Extracted skills
  `job_url`                     Original job listing/application URL
  `posted_at`                   Original posting time, if known
  `collected_at`                Time the application collected the record

Store the original provider record or useful raw response metadata where
permitted. Keep the original URL and source so the user can verify the
listing.

### Duplicate detection

A job can appear on more than one platform. Use a combination of:

-   Provider and provider job ID.
-   Normalized job URL.
-   Company name.
-   Job title.
-   Location.
-   Description similarity, where appropriate.

Do not merge records solely because their titles are similar. Preserve
multiple source links when the same vacancy is found on several
platforms.

------------------------------------------------------------------------

## 7. Suggested database entities

Initial PostgreSQL tables:

  Table                  Purpose
  ---------------------- ----------------------------------------------
  `users`                User accounts
  `resumes`              Resume file metadata and ownership
  `candidate_profiles`   Structured candidate information
  `candidate_skills`     Candidate skills
  `job_sources`          Provider/source configuration
  `jobs`                 Normalized job listings
  `job_skills`           Skills associated with jobs
  `job_embeddings`       Vector representations, if stored separately
  `job_matches`          Candidate-job scores and component details
  `saved_jobs`           Jobs saved by users
  `applications`         Application status and dates
  `search_history`       User search preferences and history

Use foreign keys and appropriate indexes. Store uploaded files securely;
avoid storing sensitive resume contents in ordinary application logs.

------------------------------------------------------------------------

## 8. Target project folder structure

This is a proposed target structure. Create it gradually rather than
creating every file immediately.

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
|   `-- package.json
|
|-- backend/
|   |-- app/
|   |   |-- main.py
|   |   |-- api/
|   |   |   |-- resumes.py
|   |   |   |-- jobs.py
|   |   |   |-- applications.py
|   |   |   `-- analytics.py
|   |   |
|   |   |-- services/
|   |   |   |-- resume_parser.py
|   |   |   |-- profile_builder.py
|   |   |   |-- job_search.py
|   |   |   |-- job_normalizer.py
|   |   |   `-- job_matcher.py
|   |   |
|   |   |-- job_sources/
|   |   |   |-- base.py
|   |   |   |-- adzuna.py
|   |   |   |-- linkedin.py
|   |   |   |-- naukri.py
|   |   |   `-- indeed.py
|   |   |
|   |   |-- agents/
|   |   |   |-- graph.py
|   |   |   |-- resume_agent.py
|   |   |   |-- search_agent.py
|   |   |   `-- career_agent.py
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
|   `-- requirements.txt
|
|-- tests/
|-- data/
|-- docs/
|   |-- architecture.md
|   |-- database_design.md
|   |-- api_design.md
|   `-- agent_workflow.md
|
|-- .env.example
|-- .gitignore
|-- Dockerfile
|-- docker-compose.yml
`-- README.md
```

The connector files for LinkedIn and Naukri are placeholders until an
authorized integration method is confirmed.

------------------------------------------------------------------------

## 9. Development roadmap

Build and test each phase before moving to the next.

### Phase 1 --- Planning and design

-   Finalize requirements.
-   Confirm architecture and technology choices.
-   Design the database.
-   Define API endpoints.
-   Define common job schema.
-   Design AI workflow.
-   Verify possible job-source access.

**Deliverable:** approved architecture and technical design.

### Phase 2 --- Application foundation

-   Set up React.
-   Set up FastAPI.
-   Connect PostgreSQL.
-   Add basic API structure.
-   Implement resume upload.

**Deliverable:** a working web application that can upload a resume.

### Phase 3 --- Resume intelligence

-   Extract PDF and DOCX text.
-   Identify skills, education, experience and projects.
-   Generate a structured candidate profile.
-   Validate the profile.
-   Allow user corrections.

**Deliverable:** a reviewed candidate profile saved in the database.

### Phase 4 --- Job discovery

-   Build the common connector interface.
-   Integrate the first accessible job API.
-   Add other authorized sources as access permits.
-   Normalize job records.
-   Remove duplicates.
-   Save source and original job links.

**Deliverable:** a combined, searchable job database.

### Phase 5 --- Matching and machine learning

-   Generate embeddings.
-   Implement semantic retrieval.
-   Implement skill and requirement matching.
-   Create baseline weighted ranking.
-   Evaluate ranking against labelled examples.
-   Display match reasons and gaps.

**Deliverable:** relevant jobs ranked against a candidate profile.

### Phase 6 --- Agentic AI and MCP

-   Create a LangGraph workflow.
-   Add LLM-based explanations.
-   Add retrieval for evidence-grounded answers where useful.
-   Expose selected functions as MCP tools where beneficial.
-   Add error handling and human approval for important actions.

**Deliverable:** an orchestrated AI job-search workflow.

### Phase 7 --- Product features

-   Build job recommendation dashboard.
-   Add filters and sorting.
-   Add saved jobs.
-   Add application tracking.
-   Add optional notifications.

**Deliverable:** a usable job-search product.

### Phase 8 --- Testing and deployment

-   Test APIs and services.
-   Evaluate resume extraction and job ranking.
-   Add authentication and access control.
-   Secure file handling and secrets.
-   Containerize with Docker.
-   Deploy to a suitable hosting provider.
-   Document setup and usage.

**Deliverable:** a tested, deployable application.

### Phase 9 --- Integrate the existing job collection project (LAST)

This is a specifically deferred requirement.

After the new application is working:

1.  Inspect the existing job collection project.
2.  Understand where and how it stores jobs.
3.  Check whether it has an API, database or export facility.
4.  Choose a safe integration method.
5.  Build a separate connector for it.
6.  Map its records to the common job schema.
7.  Add deduplication and source attribution.
8.  Test the integration and confirm that both projects still work.

Do not begin this phase during the initial implementation. The existing
project's exact integration method depends on its code and data
structure.

------------------------------------------------------------------------

## 10. Testing and evaluation plan

Testing should cover both normal software behavior and AI quality.

### Software tests

-   Resume upload accepts supported formats and rejects invalid files.
-   API validates required fields.
-   Database stores and retrieves records correctly.
-   Connectors handle provider errors and rate limits.
-   Duplicate detection does not remove distinct jobs.
-   Original job links remain available.
-   Users can only access their own resumes and saved data.

### AI and ML evaluation

  Component            Possible evaluation
  -------------------- ---------------------------------------
  Resume extraction    Field-level precision, recall and F1
  Skill extraction     Precision, recall and F1
  Job retrieval        Precision@K, Recall@K
  Ranking              NDCG@K, MRR
  Match explanations   Evidence support and factual accuracy
  System performance   Latency, failure rate and cost

Create a small manually reviewed test set before claiming that the
system is accurate. Do not treat an LLM's own confidence as proof of
correctness.

------------------------------------------------------------------------

## 11. Security, privacy and reliability

Resumes contain personal information. The application should:

-   Validate file type and size.
-   Store files in a private location.
-   Restrict access to the resume owner.
-   Avoid logging resume contents or API secrets.
-   Use environment variables for credentials.
-   Provide a way to delete resumes and associated profile data.
-   Apply authentication and authorization.
-   Use HTTPS in production.
-   Follow applicable privacy requirements and provider terms.
-   Keep job source, original URL and collection timestamp.
-   Handle unavailable or expired job listings honestly.

Do not automatically apply to jobs or send messages without explicit
user approval. The initial product should direct users to the original
application page.

------------------------------------------------------------------------

## 12. Important architectural decisions

1.  **Start as a modular monolith:** one backend application with clear
    modules is easier to build and debug than many microservices.
2.  **Use one working job source first:** prove the connector and
    matching pipeline before adding more providers.
3.  **Do not assume access to every platform:** LinkedIn and Naukri
    access must be verified.
4.  **Keep source connectors independent:** a provider change should not
    break the matching engine.
5.  **Use deterministic code for scoring:** use the LLM for language
    tasks, not as the only scoring authority.
6.  **Use PostgreSQL first:** add pgvector when semantic database search
    is needed.
7.  **Add LangGraph and MCP after the core pipeline:** learn and
    integrate them for clear reasons, not just to increase the
    technology list.
8.  **Integrate the existing job collection application last:** keep it
    outside the initial build and add it through a dedicated connector
    after inspection.

------------------------------------------------------------------------

## 13. Recommended implementation order

The practical first working version should be:

``` text
React
  |
FastAPI
  |
Resume upload and parsing
  |
Candidate profile
  |
One authorized job-source connector
  |
Common job schema
  |
PostgreSQL
  |
Basic skill matching
  |
Job results dashboard
```

Then expand to:

``` text
More job sources
  |
Semantic search and ranking
  |
LLM explanations
  |
LangGraph workflow
  |
MCP integrations
  |
Application tracking and notifications
  |
Testing and deployment
  |
Existing job collection project integration (LAST)
```

------------------------------------------------------------------------

## 14. Definition of success

The project is successful when a user can:

1.  Upload a resume.
2.  Review and correct their extracted profile.
3.  Search jobs across the sources that the application is authorized to
    access.
4.  See combined results without unnecessary duplicates.
5.  Understand why each job is recommended.
6.  See missing skills and relevant learning suggestions.
7.  Open the original job listing.
8.  Save jobs and track applications.
9.  Receive useful updates if notifications are enabled.

The system should be modular, testable, secure and explainable. Every
technology should have a clear responsibility, and the project should
remain useful even if one job provider becomes unavailable.
