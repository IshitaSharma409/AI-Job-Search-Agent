"""Comprehensive End-to-End User Journey & Audit Test Suite."""

import time
import threading
from pathlib import Path
import pytest
import requests
import uvicorn

from backend.app.main import app
from backend.app.core.config import settings

TEST_SERVER_PORT = 8004
BASE_URL = f"http://127.0.0.1:{TEST_SERVER_PORT}"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module", autouse=True)
def live_server():
    """Start an ephemeral background Uvicorn server for the test session."""
    server = uvicorn.Server(
        config=uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=TEST_SERVER_PORT,
            log_level="warning",
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server readiness
    retries = 25
    ready = False
    for _ in range(retries):
        try:
            r = requests.get(f"{BASE_URL}/health", timeout=1)
            if r.status_code == 200:
                ready = True
                break
        except requests.RequestException:
            time.sleep(0.1)

    assert ready, f"Test server failed to start on {BASE_URL}"
    yield
    server.should_exit = True
    thread.join(timeout=2)


def test_journey_step1_health_and_welcome():
    """Step 1: Check root welcome and system health."""
    r_root = requests.get(f"{BASE_URL}/")
    assert r_root.status_code == 200
    assert "documentation" in r_root.json()

    r_health = requests.get(f"{BASE_URL}/health")
    assert r_health.status_code == 200
    data = r_health.json()
    assert data["status"] == "ok"
    assert data["services"]["database"] == "ready"


def test_journey_step2_resume_upload_and_parsing():
    """Step 2 & 3: Upload resume.pdf, verify extraction of text and skills."""
    resume_file = PROJECT_ROOT / "resume.pdf"
    assert resume_file.exists(), "Sample resume.pdf must exist for testing"

    with open(resume_file, "rb") as f:
        files = {"file": ("resume.pdf", f, "application/pdf")}
        response = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/resumes/upload", files=files)

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "parsed"
    assert "resume_id" in data
    assert data["skills_count"] > 0
    assert "Python" in data["skills_detected"]


def test_journey_step3_resume_upload_rejections():
    """Test security & validation: reject unsupported files and oversized content."""
    # Reject .txt file
    fake_txt = ("notes.txt", b"Unsupported file content", "text/plain")
    r_bad = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/resumes/upload", files={"file": fake_txt})
    assert r_bad.status_code == 400
    assert "INVALID_FILE_TYPE" in r_bad.text

    # Reject empty or corrupt file
    corrupt_pdf = ("empty.pdf", b"", "application/pdf")
    r_corrupt = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/resumes/upload", files={"file": corrupt_pdf})
    assert r_corrupt.status_code == 422


def test_journey_step4_profile_review_and_correction():
    """Step 4 & 5: Review candidate profile and save user corrections."""
    # Get current profile
    r_get = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/profiles/current")
    assert r_get.status_code == 200
    profile = r_get.json()
    assert len(profile["skills"]) > 0

    # User corrects profile
    update_data = {
        "summary": "Senior AI & Machine Learning Engineer with production experience.",
        "skills": ["Python", "Machine Learning", "FastAPI", "React", "Docker", "PyTorch", "PostgreSQL"],
        "desired_roles": ["AI Engineer", "ML Engineer"],
        "preferred_locations": ["India", "Remote"],
        "work_arrangement": "Remote",
    }
    r_put = requests.put(f"{BASE_URL}{settings.API_V1_PREFIX}/profiles/current", json=update_data)
    assert r_put.status_code == 200
    assert r_put.json()["status"] == "updated"
    assert "PyTorch" in r_put.json()["profile"]["skills"]


def test_journey_step5_job_search_and_existing_integration():
    """Step 6 & 7: Search jobs combining live feeds and user's existing collection."""
    payload = {
        "query": "Machine Learning",
        "location": "India",
        "work_arrangement": "remote",
        "limit": 30,
    }
    response = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total_results"] > 0
    results = data["results"]

    # Verify fields conform to CommonJobRecord
    sample_job = results[0]
    required_fields = ["id", "title", "company", "location", "work_arrangement", "score", "job_url", "content_hash"]
    for field in required_fields:
        assert field in sample_job, f"Field '{field}' missing in job record"

    # Verify multi-factor scoring breakdown and grounded explanation
    assert "score_breakdown" in sample_job
    assert "skills_score" in sample_job["score_breakdown"]
    assert "semantic_score" in sample_job["score_breakdown"]
    assert len(sample_job["explanation"]) > 10


def test_journey_step6_deduplication_integrity():
    """Step 8: Verify content hashes ensure unique non-duplicated results."""
    payload = {"query": "Developer", "limit": 40}
    response = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/search", json=payload)
    results = response.json()["results"]

    hashes = [job["content_hash"] for job in results]
    assert len(hashes) == len(set(hashes)), "Duplicate content hashes found in search feed!"


def test_journey_step7_saved_jobs_from_sqlite():
    """Step 12: Verify saved jobs retrieves the 218 jobs from user's job_agent.db."""
    response = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/saved")
    assert response.status_code == 200
    saved = response.json()
    assert len(saved) > 50, f"Expected saved jobs from job_agent.db, found {len(saved)}"
    assert "title" in saved[0]
    assert "company" in saved[0]


def test_journey_step8_application_tracker_pipeline():
    """Step 13: Test complete Kanban application tracker lifecycle."""
    # 1. Create tracked application
    new_app = {
        "job_id": "job_audit_101",
        "job_title": "AI Product Engineer",
        "company": "DeepMind Partner",
        "status": "applied",
        "notes": "Applied via referral link.",
    }
    r_create = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/applications/", json=new_app)
    assert r_create.status_code == 201
    app_id = r_create.json()["id"]

    # 2. Get applications list filtered by status
    r_list = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/applications/?status_filter=applied")
    assert r_list.status_code == 200
    applied_ids = [a["id"] for a in r_list.json()]
    assert app_id in applied_ids

    # 3. Update application status to interviewing
    r_update = requests.patch(
        f"{BASE_URL}{settings.API_V1_PREFIX}/applications/{app_id}",
        json={"status": "interviewing", "notes": "Passed initial screening round."},
    )
    assert r_update.status_code == 200
    assert r_update.json()["status"] == "interviewing"

    # 4. Delete application
    r_del = requests.delete(f"{BASE_URL}{settings.API_V1_PREFIX}/applications/{app_id}")
    assert r_del.status_code == 204


def test_journey_step9_existing_collector_sync_and_webhook():
    """Step 14: Test Phase 24 integration endpoints for existing collector."""
    # Test one-click sync
    r_sync = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/sync/existing")
    assert r_sync.status_code == 200
    assert r_sync.json()["synced_count"] > 0

    # Test external script push webhook
    payload = {
        "title": "Machine Learning Research Intern",
        "company": "AI Frontier",
        "job_url": "https://example.com/jobs/frontier-ml",
        "source": "daily_alert.py automated collector",
        "location": "Bengaluru, India",
        "skills": ["Python", "PyTorch", "Transformers"],
    }
    r_webhook = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/import/existing", json=payload)
    assert r_webhook.status_code == 201
    assert r_webhook.json()["status"] == "imported"
    assert r_webhook.json()["job"]["match_score"] > 50


def test_journey_step10_security_and_cors():
    """Step 15: Security audit - CORS and headers."""
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "GET",
    }
    response = requests.options(f"{BASE_URL}/health", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"
