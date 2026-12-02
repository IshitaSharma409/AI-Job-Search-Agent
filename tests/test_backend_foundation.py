"""Automated test suite for Phase 3: Backend Foundation with FastAPI."""

import asyncio
import time
import threading
import requests
import pytest
import uvicorn
from backend.app.main import app
from backend.app.core.config import settings

TEST_SERVER_PORT = 8003
BASE_URL = f"http://127.0.0.1:{TEST_SERVER_PORT}"


@pytest.fixture(scope="module", autouse=True)
def live_server():
    """Start an ephemeral background Uvicorn server with its own event loop."""
    server = uvicorn.Server(
        config=uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=TEST_SERVER_PORT,
            log_level="warning",
        )
    )

    def _serve():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(server.serve())

    thread = threading.Thread(target=_serve, daemon=True)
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


def test_root_welcome_endpoint():
    """Verify GET / returns welcome message and docs links."""
    response = requests.get(f"{BASE_URL}/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["documentation"] == "/docs"
    assert data["health_check"] == "/health"


def test_health_check_endpoints():
    """Verify /health and /api/v1/health return ok and service status."""
    for path in ["/health", f"{settings.API_V1_PREFIX}/health"]:
        response = requests.get(f"{BASE_URL}{path}")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["app_name"] == settings.APP_NAME
        assert "services" in data
        assert data["services"]["database"] == "ready"


def test_openapi_schema_and_docs():
    """Verify OpenAPI JSON schema and Swagger docs are generated and accessible."""
    r_docs = requests.get(f"{BASE_URL}/docs")
    assert r_docs.status_code == 200
    assert "swagger" in r_docs.text.lower() or "html" in r_docs.text.lower()

    r_schema = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/openapi.json")
    assert r_schema.status_code == 200
    schema = r_schema.json()
    assert schema["info"]["title"] == settings.APP_NAME
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/jobs/search" in schema["paths"]


def test_cors_preflight_headers():
    """Verify CORS headers are returned for allowed React origin."""
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type",
    }
    response = requests.options(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/search", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"


def test_resumes_router_endpoints():
    """Verify resumes router returns list."""
    response = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/resumes/")
    assert response.status_code == 200
    resumes = response.json()
    assert isinstance(resumes, list)


def test_profiles_router_endpoints():
    """Verify candidate profile review and correction endpoints."""
    # GET profile
    r_get = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/profiles/current")
    assert r_get.status_code == 200
    profile = r_get.json()
    assert "skills" in profile

    # PUT update profile
    update_payload = {
        "summary": "Updated candidate bio",
        "skills": ["Python", "Machine Learning", "FastAPI", "React", "PostgreSQL"],
        "desired_roles": ["AI Engineer"],
        "preferred_locations": ["India"],
        "work_arrangement": "Remote",
    }
    r_put = requests.put(
        f"{BASE_URL}{settings.API_V1_PREFIX}/profiles/current",
        json=update_payload,
    )
    assert r_put.status_code == 200
    assert r_put.json()["status"] == "updated"
    assert r_put.json()["profile"]["summary"] == "Updated candidate bio"


def test_jobs_router_endpoints():
    """Verify job search and job details endpoints."""
    search_payload = {
        "query": "Machine Learning Engineer",
        "location": "India",
        "work_arrangement": "remote",
        "employment_type": "full_time",
    }
    response = requests.post(
        f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/search",
        json=search_payload,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_results"] >= 1
    assert "results" in data
    assert len(data["results"]) >= 1
    first_job = data["results"][0]
    job_id = first_job["id"]

    # GET job detail
    r_detail = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/jobs/{job_id}")
    assert r_detail.status_code == 200
    detail = r_detail.json()
    assert detail["id"] == job_id
    assert detail["title"] == first_job["title"]
    assert "score_breakdown" in detail


def test_applications_router_endpoints():
    """Verify application tracker CRUD endpoints."""
    # GET applications list
    r_list = requests.get(f"{BASE_URL}{settings.API_V1_PREFIX}/applications/")
    assert r_list.status_code == 200
    apps = r_list.json()

    # POST new application
    new_app = {
        "job_id": "job_test_99",
        "job_title": "AI Research Intern",
        "company": "DeepMind Lab",
        "status": "applied",
        "notes": "Submitted application.",
    }
    r_create = requests.post(f"{BASE_URL}{settings.API_V1_PREFIX}/applications/", json=new_app)
    assert r_create.status_code == 201
    created_id = r_create.json()["id"]

    # PATCH update status
    r_update = requests.patch(
        f"{BASE_URL}{settings.API_V1_PREFIX}/applications/{created_id}",
        json={"status": "interviewing", "notes": "Interview scheduled."},
    )
    assert r_update.status_code == 200
    assert r_update.json()["status"] == "interviewing"

    # DELETE application
    r_delete = requests.delete(f"{BASE_URL}{settings.API_V1_PREFIX}/applications/{created_id}")
    assert r_delete.status_code == 204
