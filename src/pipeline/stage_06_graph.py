"""
src/pipeline/stage_06_graph.py
================================
Stage 6 — Graph Construction, Weighting, and Validation

Steps:
  1. Build NetworkX graph from vectorised road GeoJSON (stage 5 output)
  2. Apply flood-risk-weighted edge weights (Bhuvan DEM)
  3. Validate against OSM ground-truth (path length error)
  4. Save: GraphML + GeoJSON nodes + GeoJSON edges

Run:
    make graph
    rr pipeline run --stage 6
"""

from __future__ import annotations

import json
import sys
import time

from src.config.paths import PATHS
from src.graph.builder import RoadGraphBuilder
from src.graph.serialiser import GraphSerialiser
from src.graph.validator import GraphValidator
from src.graph.weighter import EdgeWeighter
from src.utils.logger import get_logger, setup_logging

log = get_logger(__name__, component="stage_06_graph")


def run() -> dict:
    setup_logging()
    log.info("=== STAGE 6: GRAPH CONSTRUCTION ===")
    t0 = time.time()

    # ── Step 1: Build graph ───────────────────────────────────────────────────
    vectorised_path = PATHS.outputs.geojson_dir / "roads_vectorised.geojson"
    if not vectorised_path.exists():
        # Fallback: use OSM graph directly (skip satellite pipeline)
        log.warning("vectorised_not_found_falling_back_to_osm")
        osm_path = PATHS.raw.osm / "bengaluru_karnataka_india_drive.graphml"
        if not osm_path.exists():
            raise FileNotFoundError(
                "Neither vectorised GeoJSON nor OSM GraphML found. "
                "Run stage_01_ingest and stage_05_postprocess first."
            )
        builder = RoadGraphBuilder()
        G = builder.build_from_osm_graphml(osm_path)
    else:
        builder = RoadGraphBuilder()
        G = builder.build_from_geojson(vectorised_path)

    log.info("graph_built", nodes=G.number_of_nodes(), edges=G.number_of_edges())

    # ── Step 2: Weight edges ──────────────────────────────────────────────────
    log.info("step_2_weighting_edges")
    weighter = EdgeWeighter(G)
    G = weighter.weight_all_edges()

    # ── Step 3: Validate ──────────────────────────────────────────────────────
    osm_path = PATHS.raw.osm / "bengaluru_karnataka_india_drive.graphml"
    if osm_path.exists():
        log.info("step_3_validating_against_osm")
        validator = GraphValidator(G)
        validation_report = validator.validate_against_osm(osm_path)
        log.info("validation_done", **validation_report)
        # Save validation report
        report_path = PATHS.outputs.reports_dir / "graph_validation.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w") as f:
            json.dump(validation_report, f, indent=2)
    else:
        validation_report = {"status": "skipped_no_osm"}

    # ── Step 4: Save outputs ──────────────────────────────────────────────────
    log.info("step_4_saving_graph")
    GraphSerialiser.save_graphml(G, PATHS.outputs.bengaluru_road_graph)
    GraphSerialiser.save_geojson_edges(G, PATHS.outputs.geojson_dir / "roads_weighted.geojson")
    GraphSerialiser.save_geojson_nodes(G, PATHS.outputs.geojson_dir / "nodes_weighted.geojson")

    elapsed = time.time() - t0
    summary = {
        "status": "ok",
        "n_nodes": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "validation": validation_report,
        "elapsed_s": round(elapsed, 1),
    }
    log.info("=== STAGE 6 COMPLETE ===", **summary)
    return summary


if __name__ == "__main__":
    result = run()
    sys.exit(0 if result["status"] == "ok" else 1)
