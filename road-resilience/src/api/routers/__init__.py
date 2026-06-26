"""
src/api/routers/__init__.py
============================
Router registry — import all routers here so main.py has one clean import.
"""

from src.api.routers import graph_router, analysis_router, alerts_router
from src.api.routers.pipeline_router import router as pipeline_router

__all__ = ["graph_router", "analysis_router", "alerts_router", "pipeline_router"]
