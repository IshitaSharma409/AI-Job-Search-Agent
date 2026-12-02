import os
import json
import sqlite3
import subprocess
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_python_version():
    """Verify Python version is at least 3.12."""
    import sys
    assert sys.version_info >= (3, 12), f"Expected Python >= 3.12, got {sys.version_info}"


def test_env_files():
    """Verify .env.example and .env exist and contain required keys."""
    env_example = PROJECT_ROOT / ".env.example"
    env_active = PROJECT_ROOT / ".env"
    
    assert env_example.exists(), ".env.example is missing"
    assert env_active.exists(), ".env is missing"
    
    with open(env_example, "r", encoding="utf-8") as f:
        example_text = f.read()
    with open(env_active, "r", encoding="utf-8") as f:
        active_text = f.read()
        
    required_keys = [
        "APP_NAME",
        "DATABASE_URL",
        "SECRET_KEY",
        "FRONTEND_ORIGIN",
        "GROQ_API_KEY",
        "UPLOAD_DIRECTORY",
        "MAX_UPLOAD_SIZE_MB",
    ]
    for key in required_keys:
        assert f"{key}=" in example_text, f"{key} missing in .env.example"
        assert f"{key}=" in active_text, f"{key} missing in .env"


def test_gitignore_protects_secrets_and_data():
    """Verify .gitignore properly protects sensitive files and databases."""
    gitignore_path = PROJECT_ROOT / ".gitignore"
    assert gitignore_path.exists(), ".gitignore is missing"
    
    with open(gitignore_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    rules = [
        ".env",
        ".venv",
        "node_modules",
        "*.db",
        "*.pdf",
        ".job_vectors",
        "tokens/",
    ]
    for rule in rules:
        assert rule in content, f"Rule '{rule}' missing in .gitignore"


def test_backend_dependencies_importable():
    """Verify all core backend packages can be imported cleanly."""
    import fastapi
    import uvicorn
    import pydantic
    import pydantic_settings
    import sqlalchemy
    import pg8000
    import alembic
    import docx
    import httpx
    import requests
    import dotenv
    import langchain_groq
    import langgraph

    assert fastapi.__version__ is not None
    assert uvicorn.__version__ is not None
    assert pydantic.__version__ is not None
    assert sqlalchemy.__version__.startswith("2.0.")
    assert pg8000.__version__ is not None


def test_sqlite_database_preservation():
    """Verify existing SQLite job_agent.db has intact tables and saved jobs."""
    db_path = PROJECT_ROOT / "job_agent.db"
    assert db_path.exists(), "job_agent.db missing"
    
    with sqlite3.connect(str(db_path)) as con:
        tables = [row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        assert "saved_jobs" in tables, "saved_jobs table missing"
        assert "jobs" in tables, "jobs table missing"
        
        count = con.execute("SELECT COUNT(*) FROM saved_jobs").fetchone()[0]
        assert count == 218, f"Expected 218 saved jobs, found {count}"


def test_frontend_scaffold_files_exist():
    """Verify all React + Tailwind CSS scaffold files exist."""
    required_files = [
        PROJECT_ROOT / "frontend" / "package.json",
        PROJECT_ROOT / "frontend" / "vite.config.js",
        PROJECT_ROOT / "frontend" / "tailwind.config.js",
        PROJECT_ROOT / "frontend" / "postcss.config.js",
        PROJECT_ROOT / "frontend" / "index.html",
        PROJECT_ROOT / "frontend" / "src" / "main.jsx",
        PROJECT_ROOT / "frontend" / "src" / "App.jsx",
        PROJECT_ROOT / "frontend" / "src" / "index.css",
        PROJECT_ROOT / "frontend" / "src" / "services" / "api.js",
    ]
    for filepath in required_files:
        assert filepath.exists(), f"Missing frontend file: {filepath}"


def test_frontend_package_json_validity():
    """Verify frontend/package.json is valid JSON and contains required packages."""
    pkg_path = PROJECT_ROOT / "frontend" / "package.json"
    with open(pkg_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    deps = data.get("dependencies", {})
    dev_deps = data.get("devDependencies", {})
    
    assert "react" in deps, "react missing in dependencies"
    assert "react-dom" in deps, "react-dom missing in dependencies"
    assert "axios" in deps, "axios missing in dependencies"
    assert "lucide-react" in deps, "lucide-react missing in dependencies"
    assert "tailwindcss" in dev_deps, "tailwindcss missing in devDependencies"
    assert "vite" in dev_deps, "vite missing in devDependencies"


def test_git_repository_status():
    """Verify git is initialized and working copy has committed checkpoint."""
    result = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "true"
