"""
src/api/main.py
================
FastAPI application entry point.

Architecture:
  • REST API for graph data, metrics, GeoJSON exports
  • WebSocket endpoint for live simulation alerts and pipeline progress
  • Background task queue via Celery for pipeline stages
  • Prometheus metrics middleware
  • Structured request logging
  • CORS for React frontend

Run:
    uvicorn src.api.main:app --reload          # development
    gunicorn src.api.main:app -w 4 -k uvicorn.workers.UvicornWorker  # production
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

from src.api.routers import graph_router, analysis_router, pipeline_router, alerts_router
from src.config.constants import API_V1_PREFIX
from src.config.settings import settings
from src.services.graph_service import GraphService
from src.utils.logger import get_logger, setup_logging

log = get_logger(__name__, component="api")

# ── Prometheus Metrics ────────────────────────────────────────────────────────
REQUEST_COUNT = Counter(
    "rr_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_DURATION = Histogram(
    "rr_http_request_duration_seconds",
    "HTTP request duration",
    ["method", "endpoint"],
)


# ── Application Lifespan ──────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup / shutdown lifecycle."""
    setup_logging()
    log.info(
        "api_starting",
        env=settings.app_env,
        version=settings.app_version,
    )

    # Pre-load the road graph into memory (shared across requests)
    app.state.graph_service = GraphService()
    await app.state.graph_service.load()

    log.info("api_ready", host=settings.api_host, port=settings.api_port)
    yield

    log.info("api_shutting_down")
    if hasattr(app.state, "local_orchestrator") and app.state.local_orchestrator is not None:
        app.state.local_orchestrator.shutdown_all()
    app.state.graph_service.unload()


# ── App Factory ───────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="Road Resilience API",
        description=(
            "India's first satellite-to-resilience road network analysis API. "
            "Powered by SegFormer-B2 + NetworkX + Bengaluru OSM. "
            "Built for ISRO BAH 2026."
        ),
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── Middleware ────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    @app.middleware("http")
    async def metrics_middleware(request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        endpoint = request.url.path
        REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
        REQUEST_DURATION.labels(request.method, endpoint).observe(duration)
        log.info(
            "http_request",
            method=request.method,
            path=endpoint,
            status=response.status_code,
            duration_ms=round(duration * 1000, 1),
        )
        return response

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(graph_router.router, prefix=API_V1_PREFIX)
    app.include_router(analysis_router.router, prefix=API_V1_PREFIX)
    app.include_router(pipeline_router.router, prefix=API_V1_PREFIX)
    app.include_router(alerts_router.router, prefix=API_V1_PREFIX)

    # ── Health & Metrics ──────────────────────────────────────────────────────
    @app.get("/health", tags=["system"])
    async def health_check() -> dict:
        return {
            "status": "ok",
            "version": settings.app_version,
            "env": settings.app_env,
            "graph_loaded": hasattr(app.state, "graph_service")
            and app.state.graph_service.is_loaded,
        }

    @app.get("/metrics", tags=["system"])
    async def prometheus_metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.get("/", tags=["system"])
    async def root() -> dict:
        return {
            "name": "Road Resilience API",
            "version": settings.app_version,
            "docs": "/docs",
        }

    return app


# ── ASGI App Instance ─────────────────────────────────────────────────────────
app = create_app()
