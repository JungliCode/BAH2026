"""
src/api/routers/graph_router.py
================================
REST endpoints for road graph data and GeoJSON exports.

Endpoints:
  GET  /api/v1/graph/stats          — node/edge counts, component info
  GET  /api/v1/graph/geojson        — full road network as GeoJSON
  GET  /api/v1/graph/criticality    — criticality heatmap GeoJSON
  GET  /api/v1/graph/nodes/{id}     — single node detail + neighbours
  GET  /api/v1/graph/path           — shortest path between two nodes
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import ORJSONResponse

from src.api.schemas.graph_schemas import (
    GraphStatsResponse,
    NodeDetailResponse,
    PathResponse,
)
from src.config.constants import MAX_GEOJSON_FEATURES_PER_RESPONSE
from src.services.graph_service import GraphService
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_router")

router = APIRouter(prefix="/graph", tags=["Graph"])


def get_graph_service(request: Request) -> GraphService:
    """FastAPI DI: pull the pre-loaded GraphService from app state."""
    return request.app.state.graph_service


# ── Stats ─────────────────────────────────────────────────────────────────────

@router.get("/stats", response_model=GraphStatsResponse)
async def get_graph_stats(
    gs: GraphService = Depends(get_graph_service),
) -> GraphStatsResponse:
    """Return basic graph statistics — node/edge counts and connectivity info."""
    stats = gs.get_stats()
    return GraphStatsResponse(**stats)


# ── GeoJSON — full network ─────────────────────────────────────────────────────

@router.get("/geojson")
async def get_geojson(
    bbox: str | None = Query(None, description="west,south,east,north in WGS84"),
    limit: int = Query(MAX_GEOJSON_FEATURES_PER_RESPONSE, le=MAX_GEOJSON_FEATURES_PER_RESPONSE),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """
    Return the road network as a GeoJSON FeatureCollection.
    Optionally filter by bounding box and limit feature count.
    """
    bbox_tuple = None
    if bbox:
        try:
            parts = [float(x) for x in bbox.split(",")]
            if len(parts) != 4:
                raise ValueError()
            bbox_tuple = tuple(parts)  # (W, S, E, N)
        except ValueError:
            raise HTTPException(400, "bbox must be 'west,south,east,north' floats")

    fc = gs.get_geojson(bbox=bbox_tuple, limit=limit)
    return ORJSONResponse(content=fc)


# ── GeoJSON — criticality heatmap ─────────────────────────────────────────────

@router.get("/criticality")
async def get_criticality_map(
    top_n: int = Query(50, le=200, description="Return top N critical nodes only"),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """
    Return road nodes coloured by betweenness centrality (criticality score).
    Use this to render the heatmap layer in the dashboard.
    """
    fc = gs.get_criticality_geojson(top_n=top_n)
    return ORJSONResponse(content=fc)


# ── Node detail ───────────────────────────────────────────────────────────────

@router.get("/nodes/{node_id}", response_model=NodeDetailResponse)
async def get_node_detail(
    node_id: str,
    gs: GraphService = Depends(get_graph_service),
) -> NodeDetailResponse:
    """Return attributes and neighbour list for a single node."""
    detail = gs.get_node_detail(node_id)
    if detail is None:
        raise HTTPException(404, f"Node '{node_id}' not found")
    return NodeDetailResponse(**detail)


# ── Shortest path ─────────────────────────────────────────────────────────────

@router.get("/path", response_model=PathResponse)
async def get_shortest_path(
    origin: str = Query(..., description="Origin node ID"),
    destination: str = Query(..., description="Destination node ID"),
    weight: str = Query("weight", description="Edge attribute to use as weight"),
    gs: GraphService = Depends(get_graph_service),
) -> PathResponse:
    """Compute and return the shortest weighted path between two nodes."""
    result = gs.get_shortest_path(origin, destination, weight=weight)
    if result is None:
        raise HTTPException(
            404,
            f"No path found between '{origin}' and '{destination}'",
        )
    return PathResponse(**result)
