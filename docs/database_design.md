# PostgreSQL Database Design & Schema Specification (Phase 1)

**Database Engine:** PostgreSQL 15+  
**Extensions:** `uuid-ossp` (or standard `gen_random_uuid()`), `vector` (pgvector for semantic search)  
**ORM:** SQLAlchemy 2.0 (Async/Declarative)  
**Migrations:** Alembic  

---

## 1. Entity-Relationship Model (ERD)

```text
       +-----------------------+
       |         users         |
       +-----------+-----------+
                   | 1
                   |
         +---------+---------+
         | n                 | n
         v                   v
+-----------------+   +---------------+
|     resumes     |   | applications  |---+
+--------+--------+   +-------+-------+   |
         | 1                  | n         |
         |                    v           |
         v            +---------------+   |
+-------------------+ |  saved_jobs   |   |
|candidate_profiles | +---------------+   |
+--------+----------+                     |
         | 1                              |
         |                                |
         v                                |
+-------------------+                     |
| candidate_skills  |                     |
+-------------------+                     |
                                          |
+-------------------+                     |
|    job_sources    |                     |
+--------+----------+                     |
         | 1                              |
         v                                |
+-------------------+   +---------------+ |
|       jobs        |<--|  job_matches  | |
+--------+----------+ n +---------------+ |
         | 1                              |
         v n                              |
+-------------------+                     |
|  job_embeddings   |<--------------------+
+-------------------+
```

---

## 2. Table Schemas & Data Dictionaries

### 2.1 `users`
Represents registered users/candidates.
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150),
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_users_email ON users(email);
```

### 2.2 `resumes`
Tracks uploaded resume files and storage keys.
```sql
CREATE TABLE resumes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    original_filename VARCHAR(255) NOT NULL,
    storage_path VARCHAR(512) NOT NULL,
    file_type VARCHAR(10) NOT NULL, -- 'pdf' or 'docx'
    file_size_bytes INTEGER NOT NULL,
    raw_text TEXT,
    processing_status VARCHAR(50) DEFAULT 'uploaded' NOT NULL, -- 'uploaded', 'processing', 'parsed', 'failed'
    uploaded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_resumes_user_id ON resumes(user_id);
```

### 2.3 `candidate_profiles`
Structured profile extracted from resume and edited by candidate.
```sql
CREATE TABLE candidate_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resume_id UUID UNIQUE NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    summary TEXT,
    education JSONB DEFAULT '[]'::jsonb NOT NULL,
    experience JSONB DEFAULT '[]'::jsonb NOT NULL,
    projects JSONB DEFAULT '[]'::jsonb NOT NULL,
    certifications JSONB DEFAULT '[]'::jsonb NOT NULL,
    desired_roles TEXT[] DEFAULT '{}'::text[],
    preferred_locations TEXT[] DEFAULT '{}'::text[],
    work_arrangement_preference VARCHAR(50) DEFAULT 'Any',
    profile_vector vector(384), -- 384-dimensional embedding from all-MiniLM-L6-v2
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_candidate_profiles_user ON candidate_profiles(user_id);
```

### 2.4 `candidate_skills`
Normalized individual skills for fast relational indexing and exact-match joins.
```sql
CREATE TABLE candidate_skills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
    skill_name VARCHAR(100) NOT NULL,
    skill_category VARCHAR(100), -- 'Programming', 'Machine Learning', 'Database', 'Cloud'
    source VARCHAR(50) DEFAULT 'resume_extracted' NOT NULL -- 'resume_extracted', 'user_added'
);

CREATE INDEX idx_candidate_skills_name ON candidate_skills(skill_name);
CREATE INDEX idx_candidate_skills_profile ON candidate_skills(profile_id);
```

### 2.5 `job_sources`
Tracks enabled job providers and their health/status.
```sql
CREATE TABLE job_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_name VARCHAR(100) UNIQUE NOT NULL, -- 'Adzuna', 'Himalayas', 'The Muse', 'Arbeitnow'
    base_url VARCHAR(255) NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE NOT NULL,
    rate_limit_per_minute INTEGER DEFAULT 60 NOT NULL,
    last_synced_at TIMESTAMPTZ
);
```

### 2.6 `jobs`
Unified, deduplicated catalog of vacancies from all authorized providers.
```sql
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES job_sources(id) ON DELETE SET NULL,
    source_name VARCHAR(100) NOT NULL,
    source_job_id VARCHAR(255),
    title VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    location VARCHAR(255) DEFAULT 'Not specified',
    work_arrangement VARCHAR(50) DEFAULT 'Not specified', -- 'Remote', 'Hybrid', 'On-site'
    employment_type VARCHAR(50) DEFAULT 'Not specified',  -- 'Full-time', 'Contract', 'Internship'
    experience_required VARCHAR(100),
    salary_min NUMERIC(12, 2),
    salary_max NUMERIC(12, 2),
    currency VARCHAR(10) DEFAULT 'INR',
    description TEXT NOT NULL,
    extracted_skills TEXT[] DEFAULT '{}'::text[],
    job_url TEXT NOT NULL,
    content_hash CHAR(64) NOT NULL, -- SHA-256 hash of normalized (title + company + location + arrangement)
    posted_at TIMESTAMPTZ,
    collected_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE UNIQUE INDEX uq_jobs_content_hash ON jobs(content_hash);
CREATE INDEX idx_jobs_title ON jobs(title);
CREATE INDEX idx_jobs_company ON jobs(company);
CREATE INDEX idx_jobs_work_arrangement ON jobs(work_arrangement);
CREATE INDEX idx_jobs_posted_at ON jobs(posted_at DESC);
```

### 2.7 `job_embeddings`
Vector representations for fast semantic similarity search.
```sql
CREATE TABLE job_embeddings (
    job_id UUID PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE,
    embedding vector(384) NOT NULL, -- 384 dimensions for all-MiniLM-L6-v2
    generated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Cosine distance HNSW index for sub-millisecond approximate nearest neighbor retrieval
CREATE INDEX idx_job_embeddings_vector ON job_embeddings USING hnsw (embedding vector_cosine_ops);
```

### 2.8 `job_matches`
Persisted match calculations, factor breakdowns, and grounded explanations.
```sql
CREATE TABLE job_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    overall_score SMALLINT NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
    skills_score SMALLINT NOT NULL CHECK (skills_score BETWEEN 0 AND 100),
    semantic_score SMALLINT NOT NULL CHECK (semantic_score BETWEEN 0 AND 100),
    experience_score SMALLINT NOT NULL CHECK (experience_score BETWEEN 0 AND 100),
    education_score SMALLINT NOT NULL CHECK (education_score BETWEEN 0 AND 100),
    preference_score SMALLINT NOT NULL CHECK (preference_score BETWEEN 0 AND 100),
    matched_skills TEXT[] DEFAULT '{}'::text[],
    missing_skills TEXT[] DEFAULT '{}'::text[],
    explanation TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_user_job_match UNIQUE (user_id, job_id)
);

CREATE INDEX idx_job_matches_score ON job_matches(overall_score DESC);
CREATE INDEX idx_job_matches_user ON job_matches(user_id);
```

### 2.9 `saved_jobs`
User bookmarks for easy retrieval.
```sql
CREATE TABLE saved_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    saved_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_user_saved_job UNIQUE (user_id, job_id)
);

CREATE INDEX idx_saved_jobs_user ON saved_jobs(user_id);
```

### 2.10 `applications`
Application tracking pipeline states and interview notes.
```sql
CREATE TABLE applications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    status VARCHAR(50) DEFAULT 'saved' NOT NULL, -- 'saved', 'applied', 'interviewing', 'offered', 'rejected'
    applied_at TIMESTAMPTZ,
    notes TEXT,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_user_job_application UNIQUE (user_id, job_id)
);

CREATE INDEX idx_applications_user_status ON applications(user_id, status);
```

---

## 3. Migration & Existing Data Retention Plan

1. **Alembic Versioning:** All migrations will be managed via Alembic revisions (`alembic/versions/`).
2. **Preserving Legacy Data:**
   - The 218 jobs currently saved in `job_agent.db` (`saved_jobs` table) will be preserved in a migration script (`scripts/migrate_sqlite_to_postgres.py`) to ensure no previous bookmarks are lost during the transition.
