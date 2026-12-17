"""FastAPI entrypoint for SCAMTRACE."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from backend.api.analyze import router as analyze_router
from backend.api.campaigns import router as campaigns_router
from backend.config import settings
from backend.database.db import get_connection, init_db
from backend.services.campaign_clustering import CampaignClusteringService
from backend.services.retrieval import RetrievalService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema, shared services, and demo Scam DNA seeds on startup."""
    init_db()
    if getattr(app.state, "retrieval_service", None) is None:
        app.state.retrieval_service = RetrievalService()
    if getattr(app.state, "clustering_service", None) is None:
        app.state.clustering_service = CampaignClusteringService()

    clustering: CampaignClusteringService = app.state.clustering_service
    with get_connection(clustering.db_path) as conn:
        existing_demo = conn.execute(
            "SELECT COUNT(*) FROM scam_reports WHERE is_demo_seed = 1"
        ).fetchone()[0]
    if existing_demo == 0 and settings.param2_api_key and settings.param2_api_key != "your_param2_api_key_here":
        await clustering.seed_demo_reports()

    yield


app = FastAPI(
    title="SCAMTRACE — Cross-Lingual Scam DNA Intelligence Network",
    version="0.4.0",
    description="Evidence-first cross-lingual scam retrieval, PII scrubbing, and Scam DNA clustering.",
    lifespan=lifespan,
)

allow_origins = list(settings.allowed_origins) or ["http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:
    """Attach baseline HTTP security headers to all API responses."""
    response: Response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.get("/health")
def health_check() -> dict[str, str]:
    """Basic health endpoint."""
    return {"status": "ok", "service": "scamtrace"}


app.include_router(analyze_router, prefix="/api")
app.include_router(campaigns_router, prefix="/api")
