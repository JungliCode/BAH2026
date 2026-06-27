"""
src/phase3/criticality_analysis.py
==================================
Module 2: Criticality Analysis

Computes Weighted Betweenness Centrality for all nodes to identify
the most critical "gatekeeper" nodes in the road network.

NetworkX uses Brandes' algorithm for centrality computation.
Time Complexity: O(V * E + V^2 * log V) for weighted graphs, where V is
the number of nodes and E is the number of edges.

Inputs:
    Baseline road graph (must have edge 'weight' attributes).
Outputs:
    List of strongly-typed GatekeeperNode objects, ranked descending by score.
Guarantees:
    - Only betweenness centrality is computed.
    - Output is sorted strictly by betweenness score, breaking ties with node_id.
    - All edge weights are validated to be positive, numeric, and finite before calculation.
"""

import math
import logging
from typing import List, cast
import networkx as nx

from src.phase3.models import GatekeeperNode
from src.phase3.config import NORMALIZE_CENTRALITY

log = logging.getLogger("phase3.criticality_analysis")


def rank_gatekeeper_nodes(G: nx.Graph) -> List[GatekeeperNode]:
    """
    Computes weighted betweenness centrality and ranks the nodes.

    Inputs:
        G (nx.Graph): The baseline road graph with positive numeric 'weight' attributes.

    Outputs:
        List[GatekeeperNode]: Sorted list of gatekeeper nodes (highest score first).
                              Ties are broken by sorting node_id in ascending order.

    Exceptions Raised:
        TypeError: If G is not a valid NetworkX Graph.
        ValueError: If graph is empty, or if an edge has an invalid or non-positive weight.
    """
    if not isinstance(G, nx.Graph):
        log.error(f"Input graph has unsupported type: {type(G).__name__}.")
        raise TypeError(f"Input must be a NetworkX Graph instance, found {type(G).__name__}.")

    if G.number_of_nodes() == 0:
        log.error("Input graph is empty.")
        raise ValueError("Cannot compute centrality on an empty graph.")

    log.info(
        f"Validating edge weights for {G.number_of_edges()} edges before centrality computation."
    )

    edges_to_check = (
        cast(nx.MultiGraph, G).edges(data=True, keys=True)
        if G.is_multigraph()
        else [(u, v, None, data) for u, v, data in G.edges(data=True)]
    )
    for u, v, key, data in edges_to_check:
        weight = data.get("weight")
        if not isinstance(weight, (int, float)):
            raise ValueError(f"Edge ({u}, {v}) has non-numeric weight: {weight}")
        if not math.isfinite(weight):
            raise ValueError(f"Edge ({u}, {v}) has infinite or NaN weight: {weight}")
        if weight <= 0:
            raise ValueError(
                f"Edge ({u}, {v}) has non-positive weight: {weight}. Weighted betweenness requires positive weights."
            )

    log.info(
        f"Computing betweenness centrality on {G.number_of_nodes()} nodes (normalization={NORMALIZE_CENTRALITY})."
    )

    # Compute Weighted Betweenness Centrality.
    try:
        centrality_scores = nx.betweenness_centrality(
            G, weight="weight", normalized=NORMALIZE_CENTRALITY
        )
    except Exception as e:
        log.error(f"Betweenness centrality calculation failed: {e}")
        raise RuntimeError(f"Failed to compute centrality: {e}")

    log.info("Betweenness centrality computed. Ranking nodes.")

    # Sort nodes descending by their betweenness score.
    # To ensure stable ranking and deterministic results, we break ties using node_id (ascending)
    # Using a tuple for sorting: (-score, node_id)
    sorted_nodes = sorted(centrality_scores.items(), key=lambda item: (-item[1], item[0]))

    gatekeeper_nodes = []
    for rank, (node_id, score) in enumerate(sorted_nodes, start=1):
        gatekeeper_nodes.append(GatekeeperNode(node_id=node_id, betweenness_score=score, rank=rank))

    log.info(
        f"Criticality analysis completed successfully. Top node: '{gatekeeper_nodes[0].node_id}' with score {gatekeeper_nodes[0].betweenness_score:.4f}."
    )
    return gatekeeper_nodes
