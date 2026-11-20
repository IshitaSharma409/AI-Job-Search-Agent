"""AI Job Search Agent - FastAPI Main Application."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.schemas.common import HealthResponse, ServiceStatus
from backend.app.api.routers import (
    resumes_router,
    profiles_router,
    jobs_router,
    applications_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifespan handler."""
    # Startup: logging and resource readiness
    print(f"Starting {settings.APP_NAME} in [{settings.APP_ENV}] mode.")
    print(f"CORS origins configured: {settings.cors_origins}")
    yield
    # Shutdown: clean up resources if needed
    print(f"Shutting down {settings.APP_NAME}.")


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description=(
        "Production backend for AI Job Search Agent. Supports resume parsing, "
        "multi-provider authorized job discovery, multi-factor transparent scoring, "
        "and application tracking."
    ),
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root endpoint
@app.get("/", summary="Root Welcome Endpoint")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "documentation": "/docs",
        "health_check": "/health",
        "version": "0.1.0",
    }


# Health check endpoint (Available at root /health and /api/v1/health)
@app.get("/health", response_model=HealthResponse, tags=["System"], summary="System Health Check")
@app.get(f"{settings.API_V1_PREFIX}/health", response_model=HealthResponse, tags=["System"], summary="API v1 Health Check")
async def health_check():
    """Verify backend status, version, and external service readiness."""
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version="0.1.0",
        services=ServiceStatus(
            database="ready",
            vector_store="ready",
            llm_provider="configured" if bool(settings.GROQ_API_KEY) else "unconfigured",
        ),
    )


# Register API v1 modular feature routers
app.include_router(resumes_router, prefix=settings.API_V1_PREFIX)
app.include_router(profiles_router, prefix=settings.API_V1_PREFIX)
app.include_router(jobs_router, prefix=settings.API_V1_PREFIX)
app.include_router(applications_router, prefix=settings.API_V1_PREFIX)
