"""
src/phase3/graph_preparation.py
===============================
Graph Preparation module for Phase III.

Validates the input graph, ensures edge weights exist (falling back to Euclidean distance),
and creates a pristine baseline deep copy for simulation.

Input:
    Healed weighted graph from Phase II (nx.Graph, nx.DiGraph, or nx.MultiGraph)
Output:
    Validated deep-copy graph ready for Phase III
Guarantees:
    - Topology preserved (Node count unchanged, Edge count unchanged)
    - Attributes preserved (all node/edge attributes survive)
    - Edge weights validated (Weight Priority: 1. Existing numeric, 2. Euclidean, 3. Default)
    - Original graph never modified (true deep-copy)
"""

import copy
import math
import logging
from typing import cast
import networkx as nx

from src.phase3.config import DEFAULT_EDGE_WEIGHT

# Setup structured logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
log = logging.getLogger("phase3.graph_preparation")


def prepare_graph(G: nx.Graph) -> nx.Graph:
    """
    Validates and prepares the input graph for Phase III analysis.

    Inputs:
        G (nx.Graph): The healed weighted road graph from Phase II.

    Outputs:
        nx.Graph: A deep copy of the validated baseline graph.

    Weight Assignment Priority:
        1. Existing numeric edge weight
        2. Euclidean distance (if endpoint coordinates exist, are numeric and finite)
        3. DEFAULT_EDGE_WEIGHT

    Time Complexity:
        O(V + E) where V is the number of nodes and E is the number of edges.

    Exceptions Raised:
        TypeError: If the input is not a valid NetworkX graph.
        ValueError: If graph is empty or node identifiers are invalid types.
    """
    log.info("Starting graph preparation.")

    if not isinstance(G, nx.Graph):
        log.error(f"Input graph has unsupported type: {type(G).__name__}.")
        raise TypeError(f"Input must be a NetworkX Graph instance, found {type(G).__name__}.")

    if len(G.nodes) == 0:
        log.error("Input graph is empty (0 nodes).")
        raise ValueError("Input graph must contain at least one node.")

    # Deep copy to avoid mutating the original Phase II graph
    baseline_G = copy.deepcopy(G)

    # Validate node identifiers
    log.info("Validating node identifiers.")
    for node in baseline_G.nodes():
        if not isinstance(node, (int, str)) or (isinstance(node, str) and not node.strip()):
            log.error(f"Node '{node}' has unsupported identifier type {type(node).__name__}.")
            raise ValueError(
                f"Node '{node}' has unsupported identifier type {type(node).__name__}. Must be int or non-empty string."
            )

    # Validate edge weights and compute Euclidean if missing
    log.info("Validating edge weights and computing missing weights if necessary.")

    # Handle both normal graphs and multigraphs safely
    edges = (
        cast(nx.MultiGraph, baseline_G).edges(data=True, keys=True)
        if baseline_G.is_multigraph()
        else [(u, v, None, data) for u, v, data in baseline_G.edges(data=True)]
    )

    for u, v, key, data in edges:
        if (
            "weight" in data
            and isinstance(data.get("weight"), (int, float))
            and math.isfinite(data["weight"])
        ):
            continue  # Weight is valid

        u_data = baseline_G.nodes[u]
        v_data = baseline_G.nodes[v]

        # Attempt Euclidean distance if coordinates exist
        if "x" in u_data and "y" in u_data and "x" in v_data and "y" in v_data:
            try:
                x1, y1 = float(u_data["x"]), float(u_data["y"])
                x2, y2 = float(v_data["x"]), float(v_data["y"])

                if (
                    math.isfinite(x1)
                    and math.isfinite(y1)
                    and math.isfinite(x2)
                    and math.isfinite(y2)
                ):
                    dist = math.hypot(x1 - x2, y1 - y2)
                    data["weight"] = dist
                    log.info(
                        f"Edge ({u}, {v}) missing valid weight. Computed Euclidean distance: {dist}"
                    )
                else:
                    data["weight"] = DEFAULT_EDGE_WEIGHT
                    log.warning(
                        f"Edge ({u}, {v}) has infinite/NaN coordinates. Assigned default weight: {DEFAULT_EDGE_WEIGHT}"
                    )
            except (ValueError, TypeError):
                data["weight"] = DEFAULT_EDGE_WEIGHT
                log.warning(
                    f"Edge ({u}, {v}) has non-numeric coordinates. Assigned default weight: {DEFAULT_EDGE_WEIGHT}"
                )
        else:
            data["weight"] = DEFAULT_EDGE_WEIGHT
            log.warning(
                f"Edge ({u}, {v}) missing weight and coordinates. Assigned default weight: {DEFAULT_EDGE_WEIGHT}"
            )

    log.info(
        f"Graph preparation completed successfully. Nodes: {baseline_G.number_of_nodes()}, Edges: {baseline_G.number_of_edges()}"
    )
    return baseline_G
