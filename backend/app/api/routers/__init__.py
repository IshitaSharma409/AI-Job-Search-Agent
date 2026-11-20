"""API Routers package."""
from backend.app.api.routers.resumes import router as resumes_router
from backend.app.api.routers.profiles import router as profiles_router
from backend.app.api.routers.jobs import router as jobs_router
from backend.app.api.routers.applications import router as applications_router

__all__ = [
    "resumes_router",
    "profiles_router",
    "jobs_router",
    "applications_router",
]
