"""
src/phase3/visualization.py
===========================
Module 6: Visualization

Only creates plots and maps. No network analysis or calculations.
"""

import logging
import networkx as nx
import matplotlib.pyplot as plt
from typing import List, Dict

from src.phase3.models import GatekeeperNode, ResilienceMetrics
from src.phase3.config import HEATMAP_CMAP, HEATMAP_ALPHA, NODE_SIZE_BASE, NODE_SIZE_MULTIPLIER

log = logging.getLogger("phase3.visualization")


def plot_resilience_curve(
    results: Dict[int, ResilienceMetrics], output_path: str = None
) -> plt.Figure:
    """Plots the resilience metrics against the number of ablated nodes."""
    log.info("Generating resilience curve plot.")
    fig, ax = plt.subplots(figsize=(8, 6))

    k_values = list(results.keys())
    resilience_indices = [m.required_resilience_index for m in results.values()]
    efficiency_ratios = [m.global_efficiency_ratio for m in results.values()]

    ax.plot(k_values, resilience_indices, marker="o", label="Required Resilience Index", color="b")
    ax.plot(k_values, efficiency_ratios, marker="s", label="Global Efficiency Ratio", color="g")

    ax.set_xlabel("Number of Gatekeeper Nodes Removed (K)")
    ax.set_ylabel("Metric Value")
    ax.set_title("Network Resilience under Targeted Ablation")
    ax.set_xticks(k_values)
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.7)

    if output_path:
        fig.savefig(output_path, bbox_inches="tight")
        log.info(f"Plot saved to {output_path}")

    return fig


def plot_graph_heatmap(
    G: nx.Graph, gatekeepers: List[GatekeeperNode] = None, output_path: str = None
) -> plt.Figure:
    """Visualizes the graph, highlighting gatekeeper nodes if provided."""
    log.info("Generating graph heatmap visualization.")
    fig, ax = plt.subplots(figsize=(10, 10))

    # Extract coordinates if available, fallback to spring layout
    pos = {}
    for n, data in G.nodes(data=True):
        if "x" in data and "y" in data:
            pos[n] = (data["x"], data["y"])

    if len(pos) < G.number_of_nodes():
        log.warning("Not all nodes have (x,y) coordinates. Falling back to spring_layout.")
        pos = nx.spring_layout(G, weight="weight", seed=42)

    # Default node styling
    node_color = "skyblue"
    node_size = [NODE_SIZE_BASE] * G.number_of_nodes()

    if gatekeepers:
        gatekeeper_scores = {g.node_id: g.betweenness_score for g in gatekeepers}
        node_color = []
        for i, n in enumerate(G.nodes()):
            score = gatekeeper_scores.get(n, 0.0)
            node_color.append(score)
            if score > 0:
                node_size[i] = NODE_SIZE_BASE + (score * NODE_SIZE_MULTIPLIER)

        nodes_plot = nx.draw_networkx_nodes(
            G,
            pos,
            ax=ax,
            node_size=node_size,
            node_color=node_color,
            cmap=plt.get_cmap(HEATMAP_CMAP),
            alpha=HEATMAP_ALPHA,
        )
        plt.colorbar(nodes_plot, ax=ax, label="Betweenness Centrality")
    else:
        nx.draw_networkx_nodes(G, pos, ax=ax, node_size=node_size, node_color=node_color)

    nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.5, edge_color="gray")

    ax.set_title("Road Network Visualization")
    ax.axis("off")

    if output_path:
        fig.savefig(output_path, bbox_inches="tight")
        log.info(f"Heatmap saved to {output_path}")

    return fig
