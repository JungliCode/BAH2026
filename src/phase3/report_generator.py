"""
src/phase3/report_generator.py
==============================
Module 6: Reporting

Generates formatted markdown reports and summaries for the analysis.
Only formats data. Performs no network calculations.
"""

import logging
from typing import Dict, List
from src.phase3.models import ResilienceMetrics, GatekeeperNode

log = logging.getLogger("phase3.report_generator")


def generate_summary_report(
    gatekeepers: List[GatekeeperNode], simulation_results: Dict[int, ResilienceMetrics]
) -> str:
    """
    Generates a formatted markdown summary report of the Phase III analysis.

    Inputs:
        gatekeepers: The ranked list of gatekeeper nodes.
        simulation_results: Dictionary mapping 'k' (nodes removed) to ResilienceMetrics.

    Outputs:
        str: A markdown-formatted report string.
    """
    log.info("Generating summary report.")

    report = ["# Phase III: Network Analysis & Stress Testing Report\n"]

    report.append("## Top 10 Critical Gatekeeper Nodes")
    report.append("| Rank | Node ID | Betweenness Score |")
    report.append("|------|---------|-------------------|")
    for g in gatekeepers[:10]:
        report.append(f"| {g.rank} | `{g.node_id}` | {g.betweenness_score:.6f} |")

    report.append("\n## Resilience Simulation Results")
    report.append(
        "| Nodes Removed (K) | Resilience Index (R) | Global Efficiency Ratio (E_r) | Baseline L | Perturbed L | Baseline E | Perturbed E |"
    )
    report.append(
        "|-------------------|----------------------|-------------------------------|------------|-------------|------------|-------------|"
    )

    for k, metrics in sorted(simulation_results.items()):
        report.append(
            f"| {k} | {metrics.required_resilience_index:.4f} | "
            f"{metrics.global_efficiency_ratio:.4f} | "
            f"{metrics.baseline_average_path:.4f} | "
            f"{metrics.perturbed_average_path:.4f} | "
            f"{metrics.baseline_efficiency:.4f} | "
            f"{metrics.perturbed_efficiency:.4f} |"
        )

    log.info("Summary report generation complete.")
    return "\n".join(report)
