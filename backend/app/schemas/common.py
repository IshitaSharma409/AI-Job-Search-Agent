"""Common schemas used across multiple API endpoints."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class ServiceStatus(BaseModel):
    database: str = "ready"
    vector_store: str = "ready"
    llm_provider: str = "configured"


class HealthResponse(BaseModel):
    status: str = Field(default="ok", description="Overall system health status")
    app_name: str
    version: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    services: ServiceStatus = Field(default_factory=ServiceStatus)


class ErrorDetail(BaseModel):
    error_code: str
    message: str
    field: Optional[str] = None


class ErrorResponse(BaseModel):
    detail: ErrorDetail


class SuccessMessage(BaseModel):
    message: str
    data: Optional[Dict[str, Any]] = None
