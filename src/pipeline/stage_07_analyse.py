"""
src/pipeline/stage_07_analyse.py
==================================
Stage 7 — Network Analysis & Stress Testing (Phase 3)

Steps:
  1. Load the constructed road graph (GraphML)
  2. Compute Centrality (Betweenness, Closeness)
  3. Identify Gatekeeper Nodes (critical bottlenecks)
  4. Perform Network Ablation Simulations (Stress Test)
  5. Save Criticality Map and Resilience Report
"""

from __future__ import annotations

import json
import time

import networkx as nx

from src.config.paths import PATHS
from src.analysis.centrality import CentralityAnalyser
from src.analysis.gatekeeper import GatekeeperAnalyser
from src.analysis.simulator import NetworkSimulator
from src.utils.logger import get_logger, setup_logging

log = get_logger(__name__, component="stage_07_analyse")


def run() -> dict:
    setup_logging()
    log.info("=== STAGE 7: NETWORK ANALYSIS & STRESS TESTING ===")
    t0 = time.time()

    graph_path = PATHS.outputs.bengaluru_road_graph
    if not graph_path.exists():
        raise FileNotFoundError(
            f"Road graph not found at {graph_path}. Run pipeline stage 6 first."
        )

    # ── Step 1: Load Graph ────────────────────────────────────────────────────
    log.info("loading_graph", path=str(graph_path))
    G = nx.read_graphml(graph_path)
    # Ensure multi-directed properties for compatibility
    if not isinstance(G, nx.MultiDiGraph):
        G = nx.MultiDiGraph(G)

    # ── Step 2: Compute Centrality ────────────────────────────────────────────
    log.info("computing_centrality")
    centrality_analyser = CentralityAnalyser(G)
    betweenness = centrality_analyser.compute("betweenness")
    nx.set_node_attributes(G, betweenness, "betweenness")

    # ── Step 3: Identify Gatekeeper Nodes ─────────────────────────────────────
    log.info("identifying_gatekeepers")
    gatekeeper = GatekeeperAnalyser(G)
    top_nodes = gatekeeper.rank(top_n=50)

    # Save Criticality Map Data
    criticality_data = {"top_nodes": top_nodes}
    PATHS.outputs.geojson_dir.mkdir(parents=True, exist_ok=True)
    with open(PATHS.outputs.criticality_map, "w") as f:
        json.dump(criticality_data, f, indent=2)

    # ── Step 4: Network Stress Testing (Simulation) ───────────────────────────
    log.info("running_network_stress_tests")
    simulator = NetworkSimulator(G)
    
    simulation_results = []
    # Simulate removal of the top 10 most critical nodes
    top_node_ids = [node["node_id"] for node in top_nodes[:10]]
    
    for idx, result in enumerate(simulator.simulate_top_n(top_node_ids, n=10)):
        res_dict = {
            "removed_node": result.removed,
            "fiedler_drop": result.fiedler_drop,
            "path_length_increase_pct": result.path_length_increase_pct,
            "disconnected_nodes_count": len(result.disconnected_nodes)
        }
        simulation_results.append(res_dict)
        log.info("simulation_result", rank=idx+1, **res_dict)

    # ── Step 5: Save Resilience Report ────────────────────────────────────────
    PATHS.outputs.reports_dir.mkdir(parents=True, exist_ok=True)
    report_data = {
        "baseline_fiedler": simulator.baseline.fiedler_value,
        "baseline_components": simulator.baseline.n_components,
        "stress_test_results": simulation_results
    }
    
    report_json_path = PATHS.outputs.reports_dir / "resilience_report.json"
    with open(report_json_path, "w") as f:
        json.dump(report_data, f, indent=2)

    elapsed = time.time() - t0
    summary = {
        "status": "ok",
        "gatekeepers_found": len(top_nodes),
        "simulations_run": len(simulation_results),
        "elapsed_s": round(elapsed, 1),
    }
    
    log.info("=== STAGE 7 COMPLETE ===", **summary)
    return summary

if __name__ == "__main__":
    run()
