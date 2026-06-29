"""
src/api/routers/analysis_router.py
====================================
REST endpoints for resilience analysis results.

Endpoints:
  GET  /api/v1/analysis/resilience          — current Fiedler value + all metrics
  GET  /api/v1/analysis/centrality          — betweenness + closeness scores
  GET  /api/v1/analysis/gatekeeper          — top-N critical nodes ranked
  POST /api/v1/analysis/simulate/node       — synchronous node removal
  POST /api/v1/analysis/simulate/edge       — synchronous edge closure
"""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from fastapi.responses import ORJSONResponse

from src.api.schemas.graph_schemas import (
    CentralityResponse,
    GatekeeperResponse,
    ResilienceResponse,
    SimulateEdgeRequest,
    SimulateNodeRequest,
    SimulationResponse,
)
from src.services.graph_service import GraphService
from src.utils.logger import get_logger

log = get_logger(__name__, component="analysis_router")

router = APIRouter(prefix="/analysis", tags=["Analysis"])


def get_graph_service(request: Request) -> GraphService:
    return request.app.state.graph_service


# ── Resilience Report ─────────────────────────────────────────────────────────

@router.get("/resilience", response_model=ResilienceResponse)
async def get_resilience(
    gs: GraphService = Depends(get_graph_service),
) -> ResilienceResponse:
    """Return the full resilience report for the current road graph."""
    report = gs.get_resilience_report()
    return ResilienceResponse(**report.to_dict())


# ── Centrality ────────────────────────────────────────────────────────────────

@router.get("/centrality")
async def get_centrality(
    metric: str = Query("betweenness", description="betweenness | closeness | eigenvector"),
    top_n: int = Query(100, le=500),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """
    Return the top-N nodes ranked by centrality metric.
    Returns a GeoJSON FeatureCollection with centrality scores as properties.
    """
    if metric not in ("betweenness", "closeness", "eigenvector"):
        raise HTTPException(400, f"metric must be one of betweenness, closeness, eigenvector")

    fc = gs.get_centrality_geojson(metric=metric, top_n=top_n)
    return ORJSONResponse(content=fc)


# ── Gatekeeper (criticality ranking) ─────────────────────────────────────────

@router.get("/gatekeeper", response_model=GatekeeperResponse)
async def get_gatekeeper(
    top_n: int = Query(50, le=200),
    bbox: str | None = Query(None, description="west,south,east,north in WGS84"),
    gs: GraphService = Depends(get_graph_service),
) -> GatekeeperResponse:
    """
    Return the top-N most critical nodes ranked by composite criticality score.
    (betweenness × flood_risk × removal_impact)
    """
    bbox_tuple = None
    if bbox:
        try:
            bbox_tuple = tuple(map(float, bbox.split(",")))
            if len(bbox_tuple) != 4:
                raise ValueError
        except ValueError:
            raise HTTPException(400, "bbox must be 'w,s,e,n'")

    nodes = gs.get_critical_nodes(top_n=top_n, bbox=bbox_tuple)
    return GatekeeperResponse(nodes=nodes, total=len(nodes))


# ── Simulation — node removal ─────────────────────────────────────────────────

@router.post("/simulate/node", response_model=SimulationResponse)
async def simulate_node_removal(
    body: SimulateNodeRequest = Body(...),
    gs: GraphService = Depends(get_graph_service),
) -> SimulationResponse:
    """
    Synchronous simulation of removing a single node.
    For interactive clicks in the dashboard; use WebSocket for real-time streaming.
    """
    from src.analysis.simulator import NetworkSimulator
    try:
        sim = NetworkSimulator(gs.graph)
        result = sim.remove_node(body.node_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    return SimulationResponse(
        removed=result.removed,
        fiedler_drop=result.fiedler_drop,
        fiedler_before=result.fiedler_before,
        fiedler_after=result.fiedler_after,
        n_components_before=result.n_components_before,
        n_components_after=result.n_components_after,
        path_length_increase_pct=result.path_length_increase_pct,
        disconnected_nodes=result.disconnected_nodes,
        rerouting_paths=result.rerouting_paths,
    )


# ── Simulation — edge closure ─────────────────────────────────────────────────

@router.post("/simulate/edge", response_model=SimulationResponse)
async def simulate_edge_closure(
    body: SimulateEdgeRequest = Body(...),
    gs: GraphService = Depends(get_graph_service),
) -> SimulationResponse:
    """Synchronous simulation of closing a road segment."""
    from src.analysis.simulator import NetworkSimulator
    try:
        sim = NetworkSimulator(gs.graph)
        result = sim.close_edge(body.u, body.v)
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    return SimulationResponse(
        removed=result.removed,
        fiedler_drop=result.fiedler_drop,
        fiedler_before=result.fiedler_before,
        fiedler_after=result.fiedler_after,
        n_components_before=result.n_components_before,
        n_components_after=result.n_components_after,
        path_length_increase_pct=result.path_length_increase_pct,
        disconnected_nodes=result.disconnected_nodes,
    )
