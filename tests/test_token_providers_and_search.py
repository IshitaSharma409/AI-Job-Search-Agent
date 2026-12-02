"""Tests for backend token loader, Greenhouse/Ashby/Lever ATS providers, PII protection,
resume-derived titles/keywords, and end-to-end API behavior via FastAPI TestClient.
"""

import json
import logging
from io import BytesIO
from pathlib import Path
from unittest.mock import patch, MagicMock

import docx
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.job_sources.token_loader import TokenConfigLoader, token_loader
from backend.app.job_sources.sources_registry import list_source_platforms
from backend.app.job_sources.multi_source_aggregator import MultiSourceJobAggregator
from backend.app.services.resume_parser import parse_resume_bytes, is_valid_job_title
from backend.app.services.resume_store import ResumeStore

client = TestClient(app)


def _make_docx_bytes(lines):
    d = docx.Document()
    for line in lines:
        d.add_paragraph(line)
    buf = BytesIO()
    d.save(buf)
    return buf.getvalue()


def test_token_loader_reads_existing_folder_without_exposing_values():
    """Verify existing tokens/ folder is detected and public summaries never leak token/slug values."""
    for pid in ("greenhouse", "ashby", "lever"):
        cfg = token_loader.get_provider_config(pid)
        summary = token_loader.get_public_status_summary(pid)

        assert cfg["file_found"] is True
        assert cfg["is_connected"] is True
        assert summary["config_detected"] is True
        assert summary["status"] == "connected"
        assert summary["configured_boards_count"] > 0

        summary_str = json.dumps(summary).lower()
        for entry in cfg["entries"]:
            ident = entry["identifier"].lower()
            # Identifiers/tokens must never appear in public status summaries
            if len(ident) >= 4:
                assert ident not in summary_str, f"Identifier leaked in public status for {pid}"


def test_sources_endpoint_hides_raw_tokens():
    """Verify /api/v1/jobs/sources reports Greenhouse, Ashby, and Lever status without raw tokens."""
    r = client.get("/api/v1/jobs/sources")
    assert r.status_code == 200
    sources = r.json()
    by_id = {s["id"]: s for s in sources}

    for pid in ("greenhouse", "ashby", "lever"):
        assert pid in by_id
        assert by_id[pid]["status"] == "connected"
        assert by_id[pid]["status_label"] == "Connected"
        cfg = token_loader.get_provider_config(pid)
        payload_text = json.dumps(by_id[pid]).lower()
        for entry in cfg["entries"]:
            ident = entry["identifier"].lower()
            if len(ident) >= 4:
                assert ident not in payload_text


def test_token_loader_graceful_missing_and_invalid_configs(tmp_path):
    """Verify missing folder, empty companies, and malformed JSON return clear non-connected statuses."""
    empty_dir = tmp_path / "missing_tokens"
    loader_missing = TokenConfigLoader(tokens_dir=empty_dir)
    for pid in ("greenhouse", "ashby", "lever"):
        s = loader_missing.get_public_status_summary(pid)
        assert s["status"] == "not_configured"
        assert s["is_connected"] is False
        assert s["requires_company_board_ids"] is True

    bad_dir = tmp_path / "bad_tokens"
    bad_dir.mkdir()
    (bad_dir / "greenhouse_tokens_india.json").write_text("{not-valid-json", encoding="utf-8")
    (bad_dir / "ahsby_tokens_india.json").write_text(json.dumps({"companies": []}), encoding="utf-8")
    loader_bad = TokenConfigLoader(tokens_dir=bad_dir)

    assert loader_bad.get_public_status_summary("greenhouse")["status"] == "access_unavailable"
    assert loader_bad.get_public_status_summary("ashby")["status"] == "not_configured"


def test_ats_fetch_sends_zero_pii_and_deduplicates(tmp_path, caplog):
    """Verify Greenhouse/Ashby/Lever fetchers send zero PII, respect endpoints, and deduplicate."""
    tok_dir = tmp_path / "tokens"
    tok_dir.mkdir()
    (tok_dir / "greenhouse_tokens_india.json").write_text(json.dumps({
        "hosts": {"us": "https://boards-api.greenhouse.io/v1/boards", "eu": "https://job-boards.eu.greenhouse.io/v1/boards"},
        "companies": [{"token": "secret_gh_board_1", "name": "AcmePay", "host": "us"}],
    }), encoding="utf-8")
    (tok_dir / "ahsby_tokens_india.json").write_text(json.dumps({
        "endpoint": "https://api.ashbyhq.com/posting-api/job-board",
        "companies": [{"slug": "secret_ashby_board_1", "name": "NeuralStudio"}],
    }), encoding="utf-8")
    (tok_dir / "lever_tokens_india.json").write_text(json.dumps({
        "endpoint": "https://api.lever.co/v0/postings",
        "companies": [{"slug": "secret_lever_board_1", "name": "FinScale"}],
    }), encoding="utf-8")

    custom_loader = TokenConfigLoader(tokens_dir=tok_dir)
    agg = MultiSourceJobAggregator(db_path=str(tmp_path / "nonexistent.db"), token_loader_instance=custom_loader)

    def fake_get(url, params=None, timeout=None, **kwargs):
        resp = MagicMock()
        resp.status_code = 200
        if "boards-api.greenhouse.io" in url:
            resp.json.return_value = {
                "jobs": [
                    {
                        "id": 101,
                        "title": "Python Backend Engineer",
                        "location": {"name": "Bengaluru, India"},
                        "absolute_url": "https://boards.greenhouse.io/acmepay/jobs/101",
                        "updated_at": "2026-11-20T10:00:00Z",
                        "content": "<p>Build FastAPI and PostgreSQL services.</p>",
                    },
                    {
                        # Duplicate role/company/location also returned by Ashby to verify SHA-256 dedup
                        "id": 102,
                        "title": "AI Engineer",
                        "location": {"name": "Remote"},
                        "absolute_url": "https://boards.greenhouse.io/acmepay/jobs/102",
                        "updated_at": "2026-11-21T10:00:00Z",
                        "content": "<p>Python LangChain RAG systems.</p>",
                    },
                ]
            }
        elif "api.ashbyhq.com" in url:
            resp.json.return_value = {
                "jobs": [
                    {
                        "id": "ash_1",
                        "title": "AI Engineer",
                        "location": "Remote",
                        "isRemote": True,
                        "workplaceType": "Remote",
                        "jobUrl": "https://jobs.ashbyhq.com/neuralstudio/ash_1",
                        "descriptionPlain": "Develop LLM agents with Python and FastAPI.",
                        "publishedAt": "2026-11-22",
                    },
                    {
                        # Same title+company+location tuple as above -> verify dedup across sources
                        "id": "ash_dup",
                        "title": "AI Engineer",
                        "location": "Remote",
                        "isRemote": True,
                        "jobUrl": "https://jobs.ashbyhq.com/acmepay/dup",
                        "descriptionPlain": "Python LangChain.",
                    },
                ]
            }
        elif "api.lever.co" in url:
            resp.json.return_value = [
                {
                    "id": "lev_1",
                    "text": "Data Analyst",
                    "categories": {"location": "Bengaluru, India", "commitment": "Full-time"},
                    "workplaceType": "hybrid",
                    "hostedUrl": "https://jobs.lever.co/finscale/lev_1",
                    "descriptionPlain": "SQL, Python, and analytics pipelines.",
                    "createdAt": 1763600000000,
                }
            ]
        return resp

    pii_markers = ["ishita", "viru", "gmail.com", "8219527205", "resume.pdf", "candidate_profile"]

    with caplog.at_level(logging.DEBUG):
        with patch("backend.app.job_sources.multi_source_aggregator.requests.get", side_effect=fake_get) as mock_get:
            res = agg.search(
                query="Python Engineer",
                location="India",
                requested_sources=["greenhouse", "ashby", "lever"],
                limit=50,
            )

    assert mock_get.call_count == 3
    for call in mock_get.call_args_list:
        call_str = json.dumps({"args": call.args, "kwargs": call.kwargs}, default=str).lower()
        for pii in pii_markers:
            assert pii not in call_str, f"PII '{pii}' must never be sent in outbound fetch!"

    assert "Greenhouse ATS" in res["sources_searched"]
    assert "Ashby ATS" in res["sources_searched"]
    assert "Lever ATS" in res["sources_searched"]
    assert res["total_results"] >= 2

    hashes = [j["content_hash"] for j in res["results"]]
    assert len(hashes) == len(set(hashes)), "SHA-256 deduplication must eliminate duplicate hashes"

    # Logs must never leak secret token identifiers
    assert "secret_gh_board_1" not in caplog.text
    assert "secret_ashby_board_1" not in caplog.text
    assert "secret_lever_board_1" not in caplog.text


def test_ats_provider_access_unavailable_handling(tmp_path, caplog):
    """Verify 401/403/404 provider errors mark source as access_unavailable without exposing tokens."""
    tok_dir = tmp_path / "tokens"
    tok_dir.mkdir()
    (tok_dir / "greenhouse_tokens_india.json").write_text(json.dumps({
        "companies": [{"token": "private_board_xyz", "name": "PrivateCo", "host": "us"}],
    }), encoding="utf-8")

    custom_loader = TokenConfigLoader(tokens_dir=tok_dir)
    agg = MultiSourceJobAggregator(db_path=str(tmp_path / "nonexistent.db"), token_loader_instance=custom_loader)

    bad_resp = MagicMock()
    bad_resp.status_code = 403

    with caplog.at_level(logging.INFO):
        with patch("backend.app.job_sources.multi_source_aggregator.requests.get", return_value=bad_resp):
            res = agg.search(query="Engineer", location="Remote", requested_sources=["greenhouse"])

    assert "Greenhouse ATS" not in res["sources_searched"]
    unavail = {u["id"]: u for u in res["sources_unavailable"]}
    assert "greenhouse" in unavail
    assert unavail["greenhouse"]["status"] == "access_unavailable"
    assert unavail["greenhouse"]["status_label"] == "Access unavailable"
    assert "private_board_xyz" not in json.dumps(res)
    assert "private_board_xyz" not in caplog.text


def test_resume_parser_does_not_turn_skills_into_titles_or_invent_defaults():
    """Verify resumes with skills-only produce empty desired_roles instead of fake titles."""
    assert is_valid_job_title("Python", ["Python"]) is False
    assert is_valid_job_title("SQL", ["SQL"]) is False
    assert is_valid_job_title("Backend Python Developer", ["Python"]) is True

    skills_only_docx = _make_docx_bytes([
        "Aarav Mehta",
        "Bengaluru, India",
        "aarav.mehta@example.com",
        "SUMMARY",
        "Enthusiastic graduate with strong foundation in programming and databases.",
        "SKILLS",
        "Python, SQL, Docker, FastAPI, React",
    ])
    parsed = parse_resume_bytes(skills_only_docx, "Aarav_SkillsOnly.docx")
    assert parsed["full_name"] == "Aarav Mehta"
    assert "Python" in parsed["skills"]
    assert parsed["desired_roles"] == []

    # Resume with explicit role in experience
    role_docx = _make_docx_bytes([
        "Neha Kapoor",
        "Pune, India",
        "neha.kapoor@example.com",
        "EXPERIENCE",
        "Backend Python Developer | CloudFin Corp | Jan 2025 - Present",
        "• Built FastAPI microservices and PostgreSQL pipelines.",
        "SKILLS",
        "Python, FastAPI, PostgreSQL, Docker",
    ])
    parsed_role = parse_resume_bytes(role_docx, "Neha_Backend.docx")
    assert "Backend Python Developer" in parsed_role["desired_roles"]
    assert "Data Analyst" not in parsed_role["desired_roles"]


def test_api_selected_resume_external_links_and_search_in_process(tmp_path):
    """Test upload, active resume switching, external-links, and /jobs/search using TestClient."""
    docx_bytes = _make_docx_bytes([
        "Rohan Verma",
        "Hyderabad, India",
        "rohan.verma@example.com",
        "EXPERIENCE",
        "Machine Learning Engineer | VisionAI Labs | Mar 2025 - Present",
        "• Built NLP and PyTorch pipelines.",
        "SKILLS",
        "Python, PyTorch, Machine learning, Docker",
    ])

    r_up = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("Rohan_ML.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert r_up.status_code == 201
    up_data = r_up.json()
    resume_id = up_data["resume_id"]
    assert "Machine Learning Engineer" in up_data["desired_roles"]

    try:
        r_prof = client.get("/api/v1/profiles/current")
        assert r_prof.status_code == 200
        prof = r_prof.json()
        assert prof["full_name"] == "Rohan Verma"
        assert "Machine Learning Engineer" in prof["desired_roles"]

        r_links = client.get("/api/v1/jobs/external-links", params={"resume_id": resume_id})
        assert r_links.status_code == 200
        links = r_links.json()
        assert links["role"] == "Machine Learning Engineer"
        assert links["location"] == "Hyderabad"
        assert links["can_launch"] is True
        assert "Machine+Learning+Engineer" in links["platforms"]["linkedin"]["url"]

        # Empty override keywords/role must not launch broken URL
        r_empty = client.get("/api/v1/jobs/external-links", params={"resume_id": resume_id, "role": "", "keywords": ""})
        assert r_empty.status_code == 200
        empty_links = r_empty.json()
        assert empty_links["can_launch"] is False
        assert empty_links["platforms"]["linkedin"]["url"] == ""

        # Local search uses selected resume without external network calls
        r_search = client.post(
            "/api/v1/jobs/search",
            json={
                "title": "Machine Learning Engineer",
                "keywords": "Machine Learning Engineer Python",
                "location": "India",
                "sources": ["local_vault"],
                "resume_id": resume_id,
                "limit": 10,
            },
        )
        assert r_search.status_code == 200
        sdata = r_search.json()
        assert sdata["resume_id_matched"] == resume_id
        assert sdata["candidate_name"] == "Rohan Verma"
        assert "Local Verified Database (job_agent.db)" in sdata["sources_searched"]
    finally:
        client.delete(f"/api/v1/resumes/{resume_id}")
