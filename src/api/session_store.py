"""
src/api/session_store.py
========================
Shared session graph store across Gunicorn worker processes.

Since the API runs with multiple worker processes, in-memory `app.state`
caches are process-local. Persisting extracted graphs to an atomic temp file
in `/tmp/rr_sessions` ensures every worker serves the same session state.
"""

from __future__ import annotations

import os
import pickle
import re
import tempfile
from pathlib import Path

import networkx as nx
from fastapi import HTTPException, Query, Request

from src.services.graph_service import GraphService
from src.utils.logger import get_logger

log = get_logger(__name__, component="session_store")

SESSION_DIR = Path(tempfile.gettempdir()) / "rr_sessions"
_SAFE_SESSION_RE = re.compile(r"[^A-Za-z0-9_-]")


def _session_path(session_id: str) -> Path:
    safe_id = _SAFE_SESSION_RE.sub("_", session_id).strip("_") or "session"
    return SESSION_DIR / f"{safe_id}.pkl"


def save_session_graph(session_id: str, graph: nx.MultiDiGraph) -> float:
    """Atomically persist a session graph and return the file mtime."""
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    target = _session_path(session_id)
    fd, tmp_name = tempfile.mkstemp(dir=str(SESSION_DIR), prefix=".tmp_", suffix=".pkl")
    try:
        with os.fdopen(fd, "wb") as f:
            pickle.dump(graph, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp_name, target)
        return target.stat().st_mtime
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def load_session_graph_if_newer(
    session_id: str, current_mtime: float = 0.0
) -> tuple[nx.MultiDiGraph, float] | None:
    """Load persisted graph if it exists and is newer than `current_mtime`."""
    path = _session_path(session_id)
    if not path.exists():
        return None
    try:
        mtime = path.stat().st_mtime
        if mtime <= current_mtime:
            return None
        with open(path, "rb") as f:
            graph = pickle.load(f)
        return graph, mtime
    except Exception as exc:
        log.warning("session_graph_load_failed", session_id=session_id, error=str(exc))
        return None


def store_local_session_graph(
    request: Request, session_id: str, graph: nx.MultiDiGraph
) -> GraphService:
    """Store a local session graph in both process state and shared session storage."""
    if not hasattr(request.app.state, "local_graphs"):
        request.app.state.local_graphs = {}

    gs = GraphService()
    gs.graph = graph
    try:
        gs._session_mtime = save_session_graph(session_id, graph)
    except Exception as exc:
        log.warning("session_graph_save_failed", session_id=session_id, error=str(exc))
        gs._session_mtime = 0.0

    request.app.state.local_graphs[session_id] = gs
    return gs


def sync_default_graph_service(gs: GraphService) -> GraphService:
    """Reload the default GraphService from shared session storage if updated."""
    current_mtime = getattr(gs, "_session_mtime", 0.0)
    loaded = load_session_graph_if_newer("default", current_mtime)
    if loaded is not None:
        graph, mtime = loaded
        gs.graph = graph
        gs._session_mtime = mtime
    return gs


def get_graph_service(
    request: Request,
    session_id: str = Query("default"),
) -> GraphService:
    """FastAPI DI: resolve default or local session GraphService across workers."""
    if session_id == "default":
        return sync_default_graph_service(request.app.state.graph_service)

    if not hasattr(request.app.state, "local_graphs"):
        request.app.state.local_graphs = {}

    gs_local = request.app.state.local_graphs.get(session_id)
    current_mtime = getattr(gs_local, "_session_mtime", 0.0) if gs_local else 0.0
    loaded = load_session_graph_if_newer(session_id, current_mtime)
    if loaded is not None:
        graph, mtime = loaded
        gs_local = GraphService()
        gs_local.graph = graph
        gs_local._session_mtime = mtime
        request.app.state.local_graphs[session_id] = gs_local

    if gs_local is None:
        raise HTTPException(
            status_code=404,
            detail="Local session not found or expired. Please upload the image again.",
        )
    return gs_local
