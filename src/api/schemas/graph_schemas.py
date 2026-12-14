"""
src/api/schemas/graph_schemas.py
==================================
Pydantic response schemas for graph API endpoints.
These are the public API contract — change with care.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class GraphStatsResponse(BaseModel):
    n_nodes: int = Field(..., description="Total number of road junctions (nodes)")
    n_edges: int = Field(..., description="Total number of road segments (edges)")
    n_components: int = Field(..., description="Number of weakly connected components")
    is_connected: bool = Field(..., description="True if graph is fully connected")
    avg_degree: float = Field(..., description="Average node degree")
    total_length_km: float = Field(..., description="Total road network length in km")


class NodeDetailResponse(BaseModel):
    node_id: str
    lat: float
    lon: float
    degree: int
    neighbours: list[str]
    betweenness: float | None = None
    flood_risk_score: float | None = None


class PathResponse(BaseModel):
    origin: str
    destination: str
    nodes: list[str] = Field(..., description="Ordered list of node IDs on the path")
    path_coords: list[list[float]] = Field(default=[], description="List of [lat, lon] coordinates for the path")
    total_length_m: float
    n_hops: int


"""
src/api/schemas/analysis_schemas.py
=====================================
Pydantic response schemas for analysis API endpoints.
"""

from pydantic import BaseModel, Field


class ResilienceResponse(BaseModel):
    fiedler_value: float
    giant_component_ratio: float
    connectivity_ratio: float
    n_components: int
    avg_clustering: float
    global_efficiency: float
    n_nodes: int
    n_edges: int
    alert: str | None = None
    is_healthy: bool = True
    lcc_fiedler_value: float = 0.0
    articulation_points_count: int = 0


class CriticalNode(BaseModel):
    node_id: str
    lat: float
    lon: float
    betweenness: float
    closeness: float
    flood_risk_score: float
    criticality_score: float   # composite ranking score
    rank: int
    removal_impact: float = 0.0
    is_articulation: bool = False


class GatekeeperResponse(BaseModel):
    nodes: list[CriticalNode]
    total: int


class CentralityResponse(BaseModel):
    metric: str
    scores: dict[str, float]


class SimulateNodeRequest(BaseModel):
    node_id: str = Field(..., description="Node ID in format 'lat,lon'")


class SimulateEdgeRequest(BaseModel):
    u: str = Field(..., description="Source node ID")
    v: str = Field(..., description="Target node ID")


class SimulationResponse(BaseModel):
    removed: str
    fiedler_drop: float
    fiedler_before: float
    fiedler_after: float
    n_components_before: int
    n_components_after: int
    path_length_increase_pct: float
    disconnected_nodes: list[str]
    rerouting_paths: dict[str, list[list[float]]] = Field(default_factory=dict)


class CascadeRequest(BaseModel):
    node_id: str = Field(..., description="Trigger node ID")
    alpha: float = Field(0.35, ge=0.0, le=5.0, description="Motter-Lai capacity tolerance factor")


class CascadeResponse(BaseModel):
    trigger_node: str
    tolerance_alpha: float
    waves: list[list[str]]
    total_failed_nodes: int
    cascade_failed_nodes: list[str]
    fiedler_before: float
    fiedler_after: float
    lcc_ratio_before: float
    lcc_ratio_after: float
    efficiency_before: float
    efficiency_after: float
    congested_edges_count: int
