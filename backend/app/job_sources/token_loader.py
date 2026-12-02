"""Backend-only loader for Greenhouse, Ashby, and Lever board/token configs.

Reads existing JSON files in the workspace `tokens/` folder without duplicating,
modifying, or exposing raw tokens/slugs in frontend payloads, API responses, or logs.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("backend.job_sources.tokens")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
DEFAULT_TOKENS_DIR = PROJECT_ROOT / "tokens"

PROVIDER_FILE_CANDIDATES: Dict[str, List[str]] = {
    "greenhouse": ["greenhouse_tokens_india.json", "greenhouse_tokens.json"],
    # Support existing `ahsby_tokens_india.json` filename as well as `ashby_*.json`
    "ashby": ["ahsby_tokens_india.json", "ashby_tokens_india.json", "ashby_tokens.json"],
    "lever": ["lever_tokens_india.json", "lever_tokens.json"],
}

DEFAULT_ENDPOINTS: Dict[str, Any] = {
    "greenhouse": {
        "us": "https://boards-api.greenhouse.io/v1/boards",
        "eu": "https://job-boards.eu.greenhouse.io/v1/boards",
    },
    "ashby": "https://api.ashbyhq.com/posting-api/job-board",
    "lever": "https://api.lever.co/v0/postings",
}


class TokenConfigLoader:
    """Safely loads and validates ATS board/token configurations from disk."""

    def __init__(self, tokens_dir: Optional[Path] = None):
        self.tokens_dir = Path(tokens_dir) if tokens_dir else DEFAULT_TOKENS_DIR

    def _find_provider_file(self, provider_id: str) -> Optional[Path]:
        if not self.tokens_dir.exists() or not self.tokens_dir.is_dir():
            return None
        for filename in PROVIDER_FILE_CANDIDATES.get(provider_id, []):
            candidate = self.tokens_dir / filename
            if candidate.is_file():
                return candidate
        return None

    def _load_json_safe(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
            logger.warning(f"Token config file '{path.name}' has unexpected root type.")
        except Exception as exc:
            # Log only the filename and error type — never raw file contents
            logger.warning(f"Failed to parse token config '{path.name}': {type(exc).__name__}")
        return None

    def get_provider_config(self, provider_id: str) -> Dict[str, Any]:
        """Load backend-only configuration and board entries for a provider."""
        pid = provider_id.lower().strip()
        file_path = self._find_provider_file(pid)
        if not file_path:
            return {
                "provider": pid,
                "file_found": False,
                "filename": None,
                "status": "not_configured",
                "is_connected": False,
                "endpoints": DEFAULT_ENDPOINTS.get(pid),
                "entries": [],
                "reason": f"No token configuration file found in tokens/ for {pid}.",
            }

        data = self._load_json_safe(file_path)
        if data is None:
            return {
                "provider": pid,
                "file_found": True,
                "filename": file_path.name,
                "status": "access_unavailable",
                "is_connected": False,
                "endpoints": DEFAULT_ENDPOINTS.get(pid),
                "entries": [],
                "reason": f"Configuration file '{file_path.name}' could not be parsed as valid JSON.",
            }

        companies = data.get("companies", [])
        if not isinstance(companies, list):
            companies = []

        valid_entries: List[Dict[str, str]] = []
        for item in companies:
            if not isinstance(item, dict):
                continue
            identifier = (item.get("token") or item.get("slug") or "").strip()
            name = (item.get("name") or "").strip()
            if not identifier:
                continue
            host = (item.get("host") or "us").strip().lower()
            valid_entries.append({
                "identifier": identifier,
                "name": name or "Employer",
                "host": host if host in ("us", "eu") else "us",
            })

        if pid == "greenhouse":
            hosts = data.get("hosts") if isinstance(data.get("hosts"), dict) else {}
            endpoints = {
                "us": str(hosts.get("us") or DEFAULT_ENDPOINTS["greenhouse"]["us"]).rstrip("/"),
                "eu": str(hosts.get("eu") or DEFAULT_ENDPOINTS["greenhouse"]["eu"]).rstrip("/"),
            }
        else:
            raw_ep = data.get("endpoint") or DEFAULT_ENDPOINTS.get(pid, "")
            endpoints = str(raw_ep).rstrip("/")

        if not valid_entries:
            return {
                "provider": pid,
                "file_found": True,
                "filename": file_path.name,
                "status": "not_configured",
                "is_connected": False,
                "endpoints": endpoints,
                "entries": [],
                "reason": f"No company board identifiers configured in '{file_path.name}'.",
            }

        return {
            "provider": pid,
            "file_found": True,
            "filename": file_path.name,
            "status": "connected",
            "is_connected": True,
            "endpoints": endpoints,
            "entries": valid_entries,
            "reason": None,
        }

    def get_public_status_summary(self, provider_id: str) -> Dict[str, Any]:
        """Return safe status metadata for UI/API without exposing any token/slug values."""
        cfg = self.get_provider_config(provider_id)
        entry_count = len(cfg["entries"])
        return {
            "provider": cfg["provider"],
            "config_detected": cfg["file_found"],
            "config_filename": cfg["filename"],
            "status": cfg["status"],
            "is_connected": cfg["is_connected"],
            "configured_boards_count": entry_count,
            "requires_company_board_ids": entry_count == 0,
            "reason": cfg["reason"],
        }


token_loader = TokenConfigLoader()
