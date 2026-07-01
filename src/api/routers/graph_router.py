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
import math
import networkx as nx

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


def get_graph_service(request: Request, session_id: str = Query("default")) -> GraphService:
    """FastAPI DI: pull the pre-loaded GraphService from app state."""
    if session_id == "default":
        return request.app.state.graph_service
    else:
        if not hasattr(request.app.state, "local_graphs") or session_id not in request.app.state.local_graphs:
            raise HTTPException(404, "Local session not found or expired.")
        return request.app.state.local_graphs[session_id]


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
    # Then apply MST healing to bridge disconnected components
    if features:
        builder = RoadGraphBuilder()
        G = builder.build_from_features(features, source_name="viewport_extract")

        # ── Gap-Tolerant Topological Healing ─────────────────────────────────
        # Only bridge disconnected components whose nearest nodes are within
        # MAX_BRIDGE_M metres of each other. This avoids creating phantom paths
        # through buildings / walls. Components further apart are left separate.
        MAX_BRIDGE_M = 5.0  # metres — only bridge genuine OSM precision gaps, NOT physical separations

        def node_coords(n):
            d = G.nodes[n]
            return d.get("y", d.get("lat", 0)), d.get("x", d.get("lon", 0))

        def haversine(la1, lo1, la2, lo2):
            R = 6_371_000
            f1, f2 = math.radians(la1), math.radians(la2)
            df, dl = math.radians(la2-la1), math.radians(lo2-lo1)
            a = math.sin(df/2)**2 + math.cos(f1)*math.cos(f2)*math.sin(dl/2)**2
            return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        components = list(nx.weakly_connected_components(G))
        log.info("graph_components_before_healing", count=len(components))
        bridges_added = 0

        if len(components) > 1:
            # For each component, try to find its nearest neighbour component
            # within the gap threshold and add one bridge edge between them.
            merged = True
            while merged and len(components) > 1:
                merged = False
                best = None  # (dist, u, v)
                reps = [next(iter(c)) for c in components]
                for i in range(len(reps)):
                    for j in range(i + 1, len(reps)):
                        la1, lo1 = node_coords(reps[i])
                        la2, lo2 = node_coords(reps[j])
                        d = haversine(la1, lo1, la2, lo2)
                        if d <= MAX_BRIDGE_M and (best is None or d < best[0]):
                            best = (d, reps[i], reps[j])

                if best:
                    dist, u, v = best
                    la1, lo1 = node_coords(u)
                    la2, lo2 = node_coords(v)
                    bridge_attrs = {
                        "length_m": dist, "weight": dist * 1.5,  # slight penalty for crossing a gap
                        "highway": "path", "width_m": 3.0,
                        "osm_id": "gap_bridge", "flood_risk_score": 0.5,
                        "geometry": f"LINESTRING ({lo1} {la1}, {lo2} {la2})",
                    }
                    G.add_edge(u, v, **bridge_attrs)
                    G.add_edge(v, u, **bridge_attrs)
                    components = list(nx.weakly_connected_components(G))
                    bridges_added += 1
                    merged = True

        log.info("graph_service_updated_from_viewport",
                 nodes=G.number_of_nodes(), edges=G.number_of_edges(),
                 components_after_healing=nx.number_weakly_connected_components(G),
                 gap_bridges_added=bridges_added)
        gs.graph = G

        # Calculate actual edge betweenness centrality for the heatmap
        try:
            # Use undirected graph for faster edge betweenness calculation
            U = nx.Graph(G)
            
            # Approximate for large graphs to save time
            k = min(U.number_of_nodes(), 100)
            edge_centrality = nx.edge_betweenness_centrality(U, k=k, weight="weight")
            # Normalize edge centrality to a 0-500 scale for the frontend colors
            if edge_centrality:
                max_cent = max(edge_centrality.values()) or 1
            else:
                max_cent = 1
                
            features = []
            for u, v, k, data in G.edges(keys=True, data=True):
                # NetworkX edge_betweenness_centrality returns edges as (u,v) or (v,u)
                cent = edge_centrality.get((u, v), edge_centrality.get((v, u), 0))
                # Map 0..max_cent to 50..500
                weight = 50 + (cent / max_cent) * 450
                
                # Reconstruct geometry from WKT or node coordinates
                geom_wkt = data.get("geometry", "")
                coords = []
                if geom_wkt and geom_wkt.startswith("LINESTRING"):
                    inner = geom_wkt[len("LINESTRING ("):-1]
                    for pair in inner.split(","):
                        parts = pair.strip().split()
                        if len(parts) >= 2:
                            coords.append([float(parts[0]), float(parts[1])])
                else:
                    d_u = G.nodes[u]
                    d_v = G.nodes[v]
                    coords = [
                        [d_u.get("x", d_u.get("lon", 0)), d_u.get("y", d_u.get("lat", 0))],
                        [d_v.get("x", d_v.get("lon", 0)), d_v.get("y", d_v.get("lat", 0))]
                    ]
                
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": coords
                    },
                    "properties": {
                        "highway": data.get("highway", "unclassified"),
                        "weight": weight,
                        "id": data.get("osm_id", f"{u}-{v}")
                    }
                })
        except Exception as e:
            log.error(f"Failed to compute edge centrality: {e}")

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


# ── Nearest node ──────────────────────────────────────────────────────────────

@router.get("/nearest")
async def get_nearest_node_endpoint(
    lat: float = Query(...),
    lon: float = Query(...),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """Find the nearest node ID to a given lat/lon."""
    node_id = gs.get_nearest_node(lat, lon)
    if node_id is None:
        raise HTTPException(404, "No nodes in graph")
    
    node_detail = gs.get_node_detail(node_id)
    return ORJSONResponse(content=node_detail)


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
