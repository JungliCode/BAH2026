"""
src/phase3/pipeline.py
======================
Phase III Pipeline Orchestrator

Coordinates the flow of data through all Phase III modules without implementing
any algorithms itself.
"""

import logging
from typing import Dict, Any
import networkx as nx

from src.phase3.config import TOP_K_VALUES
from src.phase3.models import ResilienceMetrics
from src.phase3.graph_preparation import prepare_graph
from src.phase3.criticality_analysis import rank_gatekeeper_nodes
from src.phase3.failure_simulator import simulate_node_failure
from src.phase3.network_analysis import analyze_network
from src.phase3.resilience import evaluate_resilience
from src.phase3.visualization import plot_resilience_curve, plot_graph_heatmap
from src.phase3.report_generator import generate_summary_report

log = logging.getLogger("phase3.pipeline")


def run_phase3_pipeline(G_input: nx.Graph, output_dir: str = None) -> Dict[str, Any]:
    """
    Executes the entire Phase III network analysis and stress testing pipeline.

    Inputs:
        G_input (nx.Graph): The raw healed weighted road graph from Phase II.
        output_dir (str, optional): Directory to save plots and reports.

    Outputs:
        Dict: A dictionary containing the final report, metrics, and gatekeepers.
    """
    log.info("=== Starting Phase III Pipeline ===")

    # Module 1: Graph Preparation
    baseline_G = prepare_graph(G_input)

    # Module 2: Criticality Analysis
    gatekeepers = rank_gatekeeper_nodes(baseline_G)

    # Module 4: Network Analysis (Baseline)
    baseline_metrics = analyze_network(baseline_G)

    simulation_results: Dict[int, ResilienceMetrics] = {}

    # Iterative ablation for configured K values
    for k in TOP_K_VALUES:
        if k > len(gatekeepers):
            log.warning(
                f"Requested Top-{k} ablation, but graph only has {len(gatekeepers)} nodes. Skipping."
            )
            continue

        log.info(f"--- Simulating Top-{k} Failure ---")

        # Module 3: Failure Simulator (always starting from fresh baseline_G)
        top_k_nodes = gatekeepers[:k]
        perturbed_G = simulate_node_failure(baseline_G, top_k_nodes)

        # Module 4: Network Analysis (Perturbed)
        perturbed_metrics = analyze_network(perturbed_G)

        # Module 5: Resilience Evaluation
        resilience = evaluate_resilience(baseline_metrics, perturbed_metrics)
        simulation_results[k] = resilience

    # Module 6: Visualization & Reporting
    report = generate_summary_report(gatekeepers, simulation_results)

    if output_dir:
        import os

        os.makedirs(output_dir, exist_ok=True)

        # Save plots
        curve_path = os.path.join(output_dir, "resilience_curve.png")
        plot_resilience_curve(simulation_results, output_path=curve_path)

        heatmap_path = os.path.join(output_dir, "network_heatmap.png")
        plot_graph_heatmap(baseline_G, gatekeepers, output_path=heatmap_path)

        # Save report
        report_path = os.path.join(output_dir, "phase3_report.md")
        with open(report_path, "w") as f:
            f.write(report)
        log.info(f"Artifacts saved to {output_dir}")

    log.info("=== Phase III Pipeline Complete ===")

    return {
        "report": report,
        "gatekeepers": gatekeepers,
        "simulation_results": simulation_results,
        "baseline_metrics": baseline_metrics,
    }
