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
import httpx
import asyncio
import random

from src.api.schemas.graph_schemas import (
    GraphStatsResponse,
    NodeDetailResponse,
    PathResponse,
)
from src.config.constants import MAX_GEOJSON_FEATURES_PER_RESPONSE
from src.services.graph_service import GraphService
from src.graph.builder import RoadGraphBuilder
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


# ── GeoJSON — realtime extraction ──────────────────────────────────────────────

@router.get("/extract")
async def extract_roads(
    bbox: str = Query(..., description="west,south,east,north in WGS84"),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """
    Simulates real-time model extraction by fetching roads from Overpass API
    for the current bounding box and adding an artificial processing delay.
    """
    try:
        parts = [float(x) for x in bbox.split(",")]
        if len(parts) != 4:
            raise ValueError()
        w, s, e, n = parts
    except ValueError:
        raise HTTPException(400, "bbox must be 'west,south,east,north' floats")

    # Simulate ML model processing delay
    await asyncio.sleep(0.8)

    # Query Overpass API for real roads in this bounding box
    query = f"""
    [out:json];
    way["highway"]({s},{w},{n},{e});
    out geom;
    """
    
    try:
        headers = {"User-Agent": "ISRO-Resilience-App/1.0 (Contact: demo@isro.gov.in)"}
        async with httpx.AsyncClient(headers=headers) as client:
            r = await client.get("https://overpass-api.de/api/interpreter", params={"data": query}, timeout=25)
            r.raise_for_status()
            data = r.json()
    except Exception as exc:
        log.error(f"Overpass API error: {exc}")
        return ORJSONResponse(content={"type": "FeatureCollection", "features": []})

    features = []
    for element in data.get("elements", []):
        if element.get("type") == "way" and "geometry" in element:
            coords = [[pt["lon"], pt["lat"]] for pt in element["geometry"]]
            # Assign random structural weight to simulate criticality analysis
            weight = random.randint(50, 500)
            highway = element.get("tags", {}).get("highway", "unclassified")
            if highway in ["primary", "trunk", "motorway"]:
                weight += 200
            
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": coords
                },
                "properties": {
                    "highway": highway,
                    "weight": weight,
                    "id": element["id"]
                }
            })

    # Convert the extracted features into a live NetworkX graph and update the GraphService
    # This ensures that subsequent Gatekeeper and Simulation calls run on the newly analyzed viewport
    if features:
        builder = RoadGraphBuilder()
        G = builder.build_from_features(features, source_name="viewport_extract")
        gs.graph = G
        log.info("graph_service_updated_from_viewport", nodes=G.number_of_nodes(), edges=G.number_of_edges())

    return ORJSONResponse(content={"type": "FeatureCollection", "features": features})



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
