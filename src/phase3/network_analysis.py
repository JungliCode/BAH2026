"""
src/phase3/network_analysis.py
==============================
Module 4: Network Analysis

Computes structural and performance metrics of a road network graph.
These metrics (e.g., shortest paths, connectivity, efficiency) describe
the state of the network before or after failures.

Responsibilities:
    - Input: A NetworkX Graph (baseline or perturbed).
    - Output: Strongly-typed NetworkMetrics object.
    - No resilience calculations happen here (Module 5 handles comparisons).
"""

import logging
import networkx as nx

from src.phase3.models import NetworkMetrics

log = logging.getLogger("phase3.network_analysis")


def analyze_network(G: nx.Graph) -> NetworkMetrics:
    """
    Computes connectivity, average shortest path, and global efficiency.

    Inputs:
        G (nx.Graph): The network graph to analyze.

    Outputs:
        NetworkMetrics: A populated metrics object.

    Assumptions:
        - The graph uses the "weight" attribute for shortest paths.
        - Average Shortest Path Length is mathematically undefined on disconnected graphs.
          Therefore, if disconnected, it is computed strictly on the Largest Connected Component (LCC).
        - Global Network Efficiency is computed over the entire network (all nodes) regardless of connectivity,
          since unreachable pairs simply contribute 0 distance, making it mathematically stable.

    Time Complexity:
        O(V * (E + V log V)) for all-pairs shortest paths on the LCC and efficiency.

    Exceptions Raised:
        TypeError: If G is not a valid NetworkX graph.
    """
    if not isinstance(G, nx.Graph):
        log.error(f"Input graph has unsupported type: {type(G).__name__}.")
        raise TypeError(f"Input must be a NetworkX Graph instance, found {type(G).__name__}.")

    n_nodes = G.number_of_nodes()
    if n_nodes == 0:
        log.warning("Analyzing an empty graph.")
        return NetworkMetrics(
            is_connected=False,
            num_connected_components=0,
            average_shortest_path_length=0.0,
            global_network_efficiency=0.0,
        )

    # Convert to undirected view if directed, to find connected components
    undirected_G = G if not G.is_directed() else G.to_undirected(as_view=True)

    is_connected = nx.is_connected(undirected_G)
    connected_components = list(nx.connected_components(undirected_G))
    num_components = len(connected_components)

    log.info(f"Graph connectivity: {is_connected}. Components: {num_components}.")

    # Compute Average Shortest Path Length
    if is_connected:
        if n_nodes > 1:
            avg_spl = nx.average_shortest_path_length(G, weight="weight")
        else:
            avg_spl = 0.0
    else:
        # Get Largest Connected Component (LCC)
        lcc_nodes = max(connected_components, key=len)
        lcc_G = G.subgraph(lcc_nodes)

        log.info(
            f"Graph is disconnected. Computing average shortest path strictly on the LCC ({len(lcc_nodes)} nodes)."
        )
        if len(lcc_nodes) > 1:
            avg_spl = nx.average_shortest_path_length(lcc_G, weight="weight")
        else:
            avg_spl = 0.0

    # Compute Global Network Efficiency (weighted)
    # E = 1 / (N * (N - 1)) * sum_{i != j} (1 / d(i, j))
    global_eff = _compute_weighted_global_efficiency(G)

    log.info(
        f"Network analysis complete. Avg SPL: {avg_spl:.4f}, Global Efficiency: {global_eff:.4f}"
    )

    return NetworkMetrics(
        is_connected=is_connected,
        num_connected_components=num_components,
        average_shortest_path_length=avg_spl,
        global_network_efficiency=global_eff,
    )


def _compute_weighted_global_efficiency(G: nx.Graph) -> float:
    """
    Computes weighted global efficiency manually.
    For every ordered pair (i,j):
      - If i == j, skip.
      - If j is unreachable, contribution = 0.
      - Else, contribution = 1 / shortest_path_distance.
    Finally, divide sum by N * (N - 1).
    """
    n = G.number_of_nodes()
    if n < 2:
        return 0.0

    efficiency_sum = 0.0
    # nx.all_pairs_dijkstra_path_length yields a generator of (source, dict of target -> shortest path distance).
    # It only includes targets that are reachable from the source.
    lengths = nx.all_pairs_dijkstra_path_length(G, weight="weight")
    for source, targets in lengths:
        for target, dist in targets.items():
            if source == target:
                continue
            if dist > 0:
                efficiency_sum += 1.0 / dist
            # if dist == 0 but source != target (e.g. zero-weight edge), this is theoretically impossible for valid positive weights.
            # Unreachable pairs are omitted by the dijkstra algorithm, implicitly contributing 0 to efficiency_sum.

    return efficiency_sum / (n * (n - 1))
