# REST API Specification (Phase 1)

**Framework:** FastAPI (Python 3.12)  
**Base URL:** `/api/v1`  
**Authentication:** Bearer JWT in `Authorization` header  
**Content-Type:** `application/json` (except `/resumes/upload` which is `multipart/form-data`)  

---

## 1. System & Health Check

### `GET /health`
* **Purpose:** Service health check and dependency connectivity verification.
* **Response (200 OK):**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-11-20T11:45:00Z",
  "services": {
    "database": "connected",
    "vector_store": "ready",
    "llm_provider": "available"
  }
}
```

---

## 2. Authentication Router (`/auth`)

### `POST /auth/register`
* **Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "full_name": "Ishita Sharma"
}
```
* **Response (201 Created):**
```json
{
  "user_id": "usr_9f8e7d6c",
  "email": "user@example.com",
  "message": "User registered successfully"
}
```

### `POST /auth/login`
* **Request Body (OAuth2 Form or JSON):**
```json
{
  "username": "user@example.com",
  "password": "SecurePassword123!"
}
```
* **Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

---

## 3. Resume & Profile Router (`/resumes`, `/profiles`)

### `POST /resumes/upload`
* **Content-Type:** `multipart/form-data`
* **Form Parameters:**
  - `file`: UploadFile (PDF or DOCX, max 10MB)
* **Response (202 Accepted):**
```json
{
  "resume_id": "res_a1b2c3d4",
  "filename": "Ishita_Resume.pdf",
  "file_size": 142580,
  "status": "parsed",
  "message": "Resume uploaded and profile extracted successfully"
}
```

### `GET /resumes/{resume_id}/profile`
* **Purpose:** Retrieve extracted candidate profile for review.
* **Response (200 OK):**
```json
{
  "profile_id": "prof_123456",
  "resume_id": "res_a1b2c3d4",
  "full_name": "Ishita Sharma",
  "summary": "Data Scientist with experience in Machine Learning and Python...",
  "skills": ["Python", "SQL", "Machine Learning", "FastAPI", "PostgreSQL"],
  "education": [
    {
      "degree": "M.Sc. Data Science",
      "institution": "University of Delhi",
      "graduation_year": 2024
    }
  ],
  "experience": [
    {
      "title": "Machine Learning Intern",
      "company": "AI Labs",
      "start_date": "2024-01",
      "end_date": "2024-06",
      "highlights": ["Developed recommendation models", "Built FastAPI backends"]
    }
  ],
  "updated_at": "2026-11-20T11:46:00Z"
}
```

### `PUT /resumes/{resume_id}/profile`
* **Purpose:** Save user corrections to their extracted profile.
* **Request Body:**
```json
{
  "summary": "Updated summary...",
  "skills": ["Python", "SQL", "Machine Learning", "FastAPI", "Docker", "LangGraph"],
  "education": [...],
  "experience": [...]
}
```
* **Response (200 OK):** Updated candidate profile object.

---

## 4. Job Search & Connectors Router (`/jobs`)

### `POST /jobs/search`
* **Purpose:** Triggers multi-source search across active job connectors.
* **Request Body:**
```json
{
  "query": "Machine Learning Engineer",
  "location": "India",
  "work_arrangement": "remote",
  "employment_type": "full_time",
  "sources": ["adzuna", "himalayas", "themuse"],
  "limit_per_source": 30
}
```
* **Response (200 OK):**
```json
{
  "search_id": "srch_789xyz",
  "total_found": 84,
  "deduplicated_count": 62,
  "jobs": [
    {
      "id": "job_e5f6g7h8",
      "title": "Junior ML Engineer",
      "company": "DeepTech Innovations",
      "location": "Bengaluru (Remote eligible)",
      "work_arrangement": "Remote",
      "employment_type": "Full-time",
      "salary_min": 800000,
      "salary_max": 1200000,
      "currency": "INR",
      "description": "Looking for a Python and ML engineer with experience in...",
      "skills": ["Python", "PyTorch", "FastAPI", "Docker"],
      "source": "Himalayas",
      "source_job_id": "him_10928",
      "job_url": "https://himalayas.app/jobs/ml-engineer-deeptech",
      "posted_at": "2026-11-18T10:00:00Z"
    }
  ],
  "errors": []
}
```

### `GET /jobs/{job_id}`
* **Purpose:** Fetch detailed information and original provider attribution for a single listing.

---

## 5. Matching & Ranking Router (`/matches`)

### `POST /matches/rank`
* **Purpose:** Compare a candidate profile against candidate jobs using multi-factor scoring.
* **Request Body:**
```json
{
  "resume_id": "res_a1b2c3d4",
  "job_ids": ["job_e5f6g7h8", "job_i9j0k1l2"],
  "include_llm_explanation": true
}
```
* **Response (200 OK):**
```json
{
  "ranked_jobs": [
    {
      "job_id": "job_e5f6g7h8",
      "overall_score": 88,
      "breakdown": {
        "skills_score": 90,
        "semantic_score": 85,
        "experience_score": 95,
        "education_score": 90,
        "preference_score": 80
      },
      "matched_skills": ["Python", "FastAPI", "Docker"],
      "missing_skills": ["PyTorch"],
      "explanation": "Strong alignment on backend Python and API development; candidate meets degree requirements but lacks listed PyTorch experience."
    }
  ]
}
```

---

## 6. Saved Jobs & Applications Router (`/applications`)

### `GET /applications`
* **Purpose:** Retrieve candidate's active application pipeline.
* **Query Parameters:** `status` (optional: `saved`, `applied`, `interviewing`, `offered`, `rejected`)
* **Response (200 OK):**
```json
[
  {
    "application_id": "app_998877",
    "job_id": "job_e5f6g7h8",
    "job_title": "Junior ML Engineer",
    "company": "DeepTech Innovations",
    "status": "applied",
    "applied_at": "2026-11-19T14:30:00Z",
    "notes": "Submitted application via referral on company site.",
    "updated_at": "2026-11-19T14:30:00Z"
  }
]
```

### `POST /applications`
* **Request Body:**
```json
{
  "job_id": "job_e5f6g7h8",
  "status": "applied",
  "notes": "Follow up scheduled for next Monday."
}
```
* **Response (201 Created):** Application object.

### `PATCH /applications/{application_id}`
* **Request Body:**
```json
{
  "status": "interviewing",
  "notes": "Technical round scheduled for Nov 24."
}
```

### `DELETE /applications/{application_id}`
* **Response (204 No Content)**

---

## 7. Error Handling & Standard Error Codes

All errors return a standard JSON structure:
```json
{
  "detail": {
    "error_code": "INVALID_FILE_FORMAT",
    "message": "Only PDF and DOCX files are supported. Received: .txt",
    "field": "file"
  }
}
```

| HTTP Status | Error Code | Description |
| :--- | :--- | :--- |
| **400 Bad Request** | `INVALID_INPUT` / `FILE_TOO_LARGE` | Input validation failed or file exceeded 10 MB |
| **401 Unauthorized**| `AUTHENTICATION_REQUIRED` | Missing or expired JWT token |
| **403 Forbidden**   | `ACCESS_DENIED` | User attempted to access another user's resume |
| **404 Not Found**   | `RESOURCE_NOT_FOUND` | Job ID or Resume ID does not exist |
| **422 Unprocessable**| `PARSER_FAILURE` | Corrupted PDF document without readable text layer |
| **502 Bad Gateway** | `PROVIDER_UNAVAILABLE` | External job source timed out or failed |
