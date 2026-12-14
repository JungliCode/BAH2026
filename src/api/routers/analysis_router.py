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

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, UploadFile, File, Form
from fastapi.responses import ORJSONResponse
import asyncio
import tempfile
import os
import base64
from pathlib import Path

from src.api.schemas.graph_schemas import (
    CascadeRequest,
    CascadeResponse,
    CentralityResponse,
    GatekeeperResponse,
    ResilienceResponse,
    SimulateEdgeRequest,
    SimulateNodeRequest,
    SimulationResponse,
)
from src.api.session_store import get_graph_service, store_local_session_graph
from src.services.graph_service import GraphService
from src.utils.logger import get_logger

log = get_logger(__name__, component="analysis_router")

router = APIRouter(prefix="/analysis", tags=["Analysis"])


# ── OSM Evaluation Metrics ────────────────────────────────────────────────────

@router.get("/evaluation")
async def get_evaluation_metrics(
    bbox: str = Query(..., description="west,south,east,north"),
    gs: GraphService = Depends(get_graph_service),
):
    """
    Compare extracted model graph against OSM ground truth for the given bbox.
    Computes: IoU (node overlap), Dice Score, Connectivity Ratio, Topological Accuracy.
    """
    try:
        parts = [float(x) for x in bbox.split(",")]
        if len(parts) != 4:
            raise ValueError()
        west, south, east, north = parts
    except ValueError:
        raise HTTPException(400, "bbox must be 'west,south,east,north' floats")

    try:
        model_graph = gs.graph
    except RuntimeError:
        raise HTTPException(400, "No graph loaded yet. Run extraction first.")

    # Fetch OSM ground truth for the same bbox and compute spatial + APLS metrics
    try:
        from src.analysis.evaluation import evaluate_graph_against_osm
        from src.utils.overpass import fetch_osm_graph_bbox

        osm_graph = fetch_osm_graph_bbox(
            bbox=(west, south, east, north),
            network_type="drive",
            simplify=True,
        )
        return evaluate_graph_against_osm(
            model_graph=model_graph,
            osm_graph=osm_graph,
            bbox=(west, south, east, north),
        )

    except ImportError:
        raise HTTPException(500, "osmnx not installed. Run: pip install osmnx")
    except Exception as e:
        log.error("evaluation_failed", error=str(e), exc_info=True)
        return {
            "iou": 0, "dice": 0, "r_iou": 0,
            "precision": 0, "recall": 0, "apls": 0,
            "connectivity_ratio": 0, "topological_accuracy": 0,
            "model_nodes": 0, "osm_nodes": 0,
            "generalisation": "Unknown"
        }




# ── Local Image Analysis ──────────────────────────────────────────────────────

@router.post("/analyze-local-image")
async def analyze_local_image(
    request: Request,
    file: UploadFile = File(...),
    session_id: str = Form(...)
):
    """
    Process an offline satellite image and create a cartesian-based road graph.
    The resulting graph is stored in-memory and shared across API workers, keyed by session_id.
    """
    if not file.filename:
        raise HTTPException(400, "No file provided")

    temp_dir = Path(tempfile.mkdtemp())
    img_path = temp_dir / file.filename
    try:
        with open(img_path, "wb") as f:
            f.write(await file.read())

        from src.pipeline.orchestrator import PipelineOrchestrator

        if not hasattr(request.app.state, "local_pipeline_lock"):
            request.app.state.local_pipeline_lock = asyncio.Lock()

        async with request.app.state.local_pipeline_lock:
            orchestrator = getattr(request.app.state, "local_orchestrator", None)
            if orchestrator is None:
                orchestrator = PipelineOrchestrator()
                await asyncio.to_thread(orchestrator.initialize_all)
                request.app.state.local_orchestrator = orchestrator

            result = await asyncio.to_thread(
                orchestrator.run,
                img_path,
                metadata={"is_cartesian": True},
            )

        if result.status != "success":
            raise HTTPException(500, f"Pipeline failed: {result.status}")

        G = result.graph
        if not G:
            raise HTTPException(500, "Pipeline succeeded but returned no graph.")

        # Store in both in-memory state and cross-worker session store
        store_local_session_graph(request, session_id, G)

        # Encode road_mask and skeleton as base64 PNG for frontend display
        road_mask_b64 = None
        skeleton_b64 = None
        try:
            import cv2
            import numpy as np

            def _arr_to_b64(arr: np.ndarray) -> str:
                # Ensure uint8 0-255
                if arr.max() <= 1:
                    arr = (arr * 255).astype(np.uint8)
                else:
                    arr = arr.astype(np.uint8)
                _, buf = cv2.imencode('.png', arr)
                return base64.b64encode(buf).decode('utf-8')

            if result.road_mask is not None:
                road_mask_b64 = _arr_to_b64(result.road_mask)
            if result.postprocessing is not None and result.postprocessing.skeleton is not None:
                skeleton_b64 = _arr_to_b64(result.postprocessing.skeleton)
        except Exception as enc_err:
            log.warning("mask_encoding_failed", error=str(enc_err))

        return {
            "status": "success",
            "session_id": session_id,
            "message": f"Extracted {G.number_of_nodes()} nodes and {G.number_of_edges()} edges.",
            "road_mask_b64": road_mask_b64,
            "skeleton_b64": skeleton_b64,
        }
        
    except Exception as e:
        log.error("analyze_local_image_failed", error=str(e), exc_info=True)
        raise HTTPException(500, f"Error processing image: {str(e)}")
    finally:
        # Cleanup temp file
        if img_path.exists():
            img_path.unlink()
        try:
            temp_dir.rmdir()
        except:
            pass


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


# ── Advanced: Cascading Failure, Percolation & Upgrade Recommender ───────────

@router.post("/cascade", response_model=CascadeResponse)
async def simulate_cascading_failure(
    body: CascadeRequest = Body(...),
    gs: GraphService = Depends(get_graph_service),
) -> CascadeResponse:
    """Motter-Lai capacitated cascading failure simulation with BPR congestion."""
    from src.analysis.simulator import NetworkSimulator

    try:
        res = NetworkSimulator(gs.graph).simulate_cascade(
            trigger_node=body.node_id,
            alpha=body.alpha,
        )
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    return CascadeResponse(**res.__dict__)


@router.get("/percolation")
async def get_percolation_curve(
    steps: int = Query(10, ge=3, le=30),
    strategy: str = Query("targeted", description="targeted | random"),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """Compute Schneider Percolation Robustness R and failure-progression curve."""
    if strategy not in ("targeted", "random"):
        raise HTTPException(400, "strategy must be 'targeted' or 'random'")
    from src.analysis.simulator import NetworkSimulator

    return ORJSONResponse(
        content=NetworkSimulator(gs.graph).percolation_curve(steps=steps, strategy=strategy)
    )


@router.get("/recommend-upgrades")
async def recommend_network_upgrades(
    budget_k: int = Query(5, ge=1, le=20),
    gs: GraphService = Depends(get_graph_service),
) -> ORJSONResponse:
    """Ghosh-Boyd spectral optimization recommending top-K links maximizing λ₂."""
    from src.analysis.optimizer import NetworkOptimizer

    return ORJSONResponse(
        content=NetworkOptimizer(gs.graph).recommend_upgrades(budget_k=budget_k)
    )
