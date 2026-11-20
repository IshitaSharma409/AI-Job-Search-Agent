# UI/UX Screen Design & Wireframe Specifications (Phase 1)

**Project:** AI Job Search Agent  
**Frontend Stack:** React (Vite) + Tailwind CSS + Lucide React Icons  

---

## Screen Overview & Navigation Flow

```
                      +-------------------+
                      | 1. Login/Register |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      | 2. Main Dashboard |
                      +----+-----+---+----+
                           |     |   |
         +-----------------+     |   +------------------+
         |                       |                      |
         v                       v                      v
+------------------+   +-------------------+   +--------------------+
| 3. Resume Upload |   | 5. Job Search &   |   | 8. Saved Jobs &    |
+--------+---------+   |    Preferences    |   | 9. App Tracker     |
         |             +---------+---------+   +--------------------+
         v                       |
+------------------+             v
| 4. Candidate     |   +-------------------+
|    Profile Edit  |-->| 6. Job Results    |
+------------------+   +---------+---------+
                                 |
                                 v
                       +-------------------+
                       | 7. Job Detail &   |
                       |    Match Breakdown|
                       +-------------------+
                                 |
                                 v
                       +-------------------+
                       | 10. Settings &    |
                       |     Privacy       |
                       +-------------------+
```

---

## 1. Authentication Screens (`/login`, `/register`)

### Purpose
Allows users to securely sign in or register an account.

### Wireframe Layout
- **Centered Card (Glassmorphism design):**
  - App Logo & Tagline: *"AI Job Search Agent — Transparent, Verified Career Matching"*.
  - Tab Switcher: `Sign In` | `Create Account`.
  - Input Fields: Email Address, Password (with show/hide eye toggle).
  - Validation: Real-time email syntax and password strength indicators.
  - Primary CTA: `Sign In` / `Create Account`.
  - Secondary Action: *"Forgot Password?"* / *"Continue as Guest (Demo Mode)"*.

### Associated Backend Operations
- `POST /api/auth/register`
- `POST /api/auth/login`

---

## 2. Main Dashboard (`/`)

### Purpose
Central hub summarizing candidate status, recent searches, job market insights, and application funnel metrics.

### Wireframe Layout
- **Top Navigation Bar:** Logo, Navigation Links (`Dashboard`, `Resume`, `Jobs`, `Tracker`), Profile Avatar & Logout.
- **Hero Welcome Card:** Greeting (*"Welcome back, Ishita"*), quick resume status pill (*"Resume uploaded: resume.pdf (42 skills detected)"*).
- **Metric Cards (Grid of 4):**
  1. *Total Matches Found* (e.g., 148)
  2. *Top Match Score* (e.g., 94%)
  3. *Saved Jobs* (e.g., 12)
  4. *Active Applications* (e.g., 5)
- **Quick Actions Bar:**
  - `[ Upload New Resume ]`
  - `[ Search Remote Jobs ]`
  - `[ Review Pending Applications ]`
- **Recent Top Matches Preview:** Carousel or 3-card grid of highest-scoring listings.

### Associated Backend Operations
- `GET /api/analytics/dashboard`
- `GET /api/profiles/current`

---

## 3. Resume Upload Screen (`/resume/upload`)

### Purpose
Secure drag-and-drop file ingestion supporting `.pdf` and `.docx`.

### Wireframe Layout
- **Upload Dropzone:**
  - Dashed border card with cloud-upload icon.
  - Text: *"Drag and drop your resume here, or click to browse"*.
  - Subtext: *"Supports PDF, DOCX (Max 10 MB). Scanned image PDFs are not recommended."*
- **File Preview & Progress:**
  - Once dropped, displays file icon, name, file size, and upload progress bar.
- **Privacy Notice Box:**
  - Informational alert: *"Your resume is processed privately and never shared with advertisers or third parties."*
- **Primary CTA:** `[ Process & Extract Profile ]` (disabled until valid file selected).

### Associated Backend Operations
- `POST /api/resumes/upload`

---

## 4. Candidate Profile Review Screen (`/resume/profile`)

### Purpose
Allows the candidate to review, correct, and enrich extracted information so inaccurate parsing does not penalize recommendations.

### Wireframe Layout
- **Header:** *"Review Extracted Candidate Profile"* with helper text.
- **Two-Column Responsive Grid:**
  - **Left Column: Professional Summary & Experience:**
    - Editable Textarea: Professional Summary.
    - Experience Cards (Title, Company, Duration, Bullet points) with `+ Add Position` button.
    - Education Cards (Degree, Institution, Year) with `+ Add Degree` button.
  - **Right Column: Skills & Preferences:**
    - Interactive Skill Badges (e.g., `Python` [x], `Machine Learning` [x], `SQL` [x]).
    - Skill Input Bar: Type new skill name and press Enter to append.
    - Role Target Selectors: Desired Job Titles, Preferred Locations, Target Experience Level.
- **Action Footer:**
  - `[ Discard Changes ]`
  - `[ Save & Search Jobs ]` (Primary Green Button).

### Associated Backend Operations
- `GET /api/resumes/{id}/profile`
- `PUT /api/resumes/{id}/profile`

---

## 5. Search Preferences Screen (`/jobs/search`)

### Purpose
Fine-tune search queries across multiple authorized providers.

### Wireframe Layout
- **Search Header:** Search bar with clear button (`"e.g., Data Scientist, AI Engineer, Python Developer"`).
- **Filter Pills (Horizontal Scrolling):**
  - **Location:** Text input with auto-suggestions (e.g., "India", "Bengaluru", "Remote").
  - **Work Arrangement:** `Any` | `Remote Only` | `Hybrid` | `On-site`.
  - **Employment Type:** `Full-time` | `Contract` | `Internship`.
  - **Experience Level:** `Entry-level (0-2 yrs)` | `Mid-level (3-5 yrs)` | `Senior (5+ yrs)`.
  - **Job Sources Filter:** Checkboxes for `Adzuna`, `Himalayas`, `The Muse`, `Arbeitnow`.
- **Search Button:** `[ Search Across Providers ]` (with loading spinner state).

### Associated Backend Operations
- `POST /api/jobs/search`

---

## 6. Job Results Screen (`/jobs/results`)

### Purpose
Unified feed of deduplicated, normalized, and ranked vacancies.

### Wireframe Layout
- **Results Control Bar:**
  - Total count: *"Showing 42 unique verified listings across 3 providers"*.
  - Sort dropdown: `Best Match (Score)`, `Newest First`, `Highest Salary`.
  - View Toggle: `Compact View` | `Detailed View`.
- **Job Cards List:**
  - Card Structure:
    - **Header:** Job Title, Company Name, Location, Remote Badge, Posting Date.
    - **Match Score Ring:** Colored score indicator (Green: 80–100%, Yellow: 60–79%, Gray: <60%).
    - **Matched Skills Tags:** Green badges for matched skills, Gray for neutral skills.
    - **Short Grounded Reason:** 1 sentence highlighting key qualifications match.
    - **Actions:**
      - `[ View Match Breakdown ]` (Opens modal or drawer).
      - `[ Apply on Provider Site ↗ ]` (Direct link to original posting).
      - `[ Bookmark / Save ]` (Heart icon).

### Associated Backend Operations
- `GET /api/jobs/matches`
- `POST /api/jobs/{id}/save`

---

## 7. Job Detail & Match Explanation Modal / Drawer (`/jobs/:id`)

### Purpose
In-depth diagnostic explaining exactly why a job was recommended.

### Wireframe Layout
- **Modal Overlay with Smooth Slide-in:**
  - **Job Overview:** Full job description, salary range, source platform attribution, posting timestamp.
  - **Transparent Score Breakdown:**
    - Required & Preferred Skills Match (35% weight)
    - Semantic Contextual Fit (30% weight)
    - Experience Alignment (15% weight)
    - Education Qualification (10% weight)
    - User Preference Match (10% weight)
  - **Skills Diagnostic Matrix:**
    - *Skills You Have:* List of matched keywords found in your resume.
    - *Missing / Gap Skills:* High-priority skills mentioned in the job description that were not detected in your profile.
  - **AI Grounded Explanation:**
    - Paragraph explaining suitability, strictly referencing verbatim phrases from the candidate profile and job requirements.
  - **Learning Resources Recommendation:**
    - Links or suggested topics to bridge identified skill gaps.
  - **Footer:** `[ Save to Tracker ]` and `[ Apply on Source Platform ]`.

### Associated Backend Operations
- `GET /api/jobs/{id}`
- `GET /api/jobs/{id}/explanation`

---

## 8. Saved Jobs Screen (`/saved`)

### Purpose
Manage bookmarked opportunities before applying.

### Wireframe Layout
- **List of Saved Jobs:**
  - Displays saved timestamp, match score, company, and location.
  - Filter: by minimum match score or source.
  - Actions per card:
    - `[ Move to Applications ]` (Prompts for application date and notes).
    - `[ Remove from Saved ]` (Trash icon).
    - `[ Open Listing ↗ ]`.

### Associated Backend Operations
- `GET /api/jobs/saved`
- `DELETE /api/jobs/saved/{id}`

---

## 9. Application Tracker Screen (`/applications`)

### Purpose
Kanban board or list view tracking active job applications.

### Wireframe Layout
- **Kanban Pipeline Columns:**
  1. `Saved` (Bookmarked listings)
  2. `Applied` (Resume submitted)
  3. `Screening / Interviewing` (Active contact)
  4. `Offer Received` (Success state)
  5. `Archived / Rejected`
- **Application Card:**
  - Drag-and-drop between columns.
  - Card shows role, company, applied date, interview date reminder, and personal notes.
  - Quick edit modal for updating notes and salary discussions.

### Associated Backend Operations
- `GET /api/applications`
- `POST /api/applications`
- `PATCH /api/applications/{id}`
- `DELETE /api/applications/{id}`

---

## 10. Settings & Privacy Controls Screen (`/settings`)

### Purpose
Manage profile settings, API connections, notification preferences, and data privacy.

### Wireframe Layout
- **Account Section:** Name, email, password update.
- **Job Source Preferences:** Toggle individual job providers on/off.
- **AI Configuration:** Select model mode (Local Fast vs. Groq High Precision).
- **Privacy & Data Governance:**
  - `[ Export My Data (JSON) ]`
  - `[ Delete My Resumes & History ]` (Permanent irreversible action with confirmation modal).

### Associated Backend Operations
- `GET /api/settings`
- `PUT /api/settings`
- `DELETE /api/users/me/data`
