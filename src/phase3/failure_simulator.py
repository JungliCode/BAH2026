"""
src/phase3/failure_simulator.py
===============================
Module 3: Failure Simulator

Performs targeted node ablation (removal) to simulate disasters
or attacks on critical infrastructure.

Responsibilities:
    - Input: Baseline graph, list of selected GatekeeperNodes to remove.
    - Output: Perturbed graph (a new copy with nodes/edges removed).
    - No network analysis or metrics calculation happens here.
"""

import copy
import logging
from typing import List
import networkx as nx

from src.phase3.models import GatekeeperNode

log = logging.getLogger("phase3.failure_simulator")


def simulate_node_failure(G: nx.Graph, nodes_to_remove: List[GatekeeperNode]) -> nx.Graph:
    """
    Simulates the failure of specific nodes by removing them and their incident edges.

    Inputs:
        G (nx.Graph): The pristine baseline road graph. The caller MUST pass a fresh baseline graph for each simulation run (e.g. Top-1, Top-5, Top-10) rather than a previously perturbed graph.
        nodes_to_remove (List[GatekeeperNode]): A list of gatekeeper nodes to ablate.

    Outputs:
        nx.Graph: A new perturbed graph representing the network state after failure.

    Assumptions:
        - NetworkX's `remove_nodes_from` safely handles removing incident edges automatically.
        - Does not modify the input graph G.

    Time Complexity:
        O(V_remove + E_remove) where V_remove is the number of nodes removed and
        E_remove is the number of incident edges. Plus O(V + E) for the deep copy.

    Exceptions Raised:
        TypeError: If G is not a NetworkX Graph.
    """
    log.info(f"Starting failure simulation. Request to remove {len(nodes_to_remove)} nodes.")

    if not isinstance(G, nx.Graph):
        log.error(f"Input graph has unsupported type: {type(G).__name__}.")
        raise TypeError(f"Input must be a NetworkX Graph instance, found {type(G).__name__}.")

    # Create a deep copy to ensure the baseline is not mutated
    perturbed_G = copy.deepcopy(G)

    # Extract node IDs from the strongly typed GatekeeperNode objects
    node_ids_to_remove = [node.node_id for node in nodes_to_remove]

    # Check if nodes exist in the graph (log warnings for any missing nodes)
    missing_nodes = [node_id for node_id in node_ids_to_remove if not perturbed_G.has_node(node_id)]
    if missing_nodes:
        log.warning(
            f"The following nodes requested for removal are not in the graph: {missing_nodes}"
        )

    # Remove nodes and their incident edges
    perturbed_G.remove_nodes_from(node_ids_to_remove)

    log.info(
        f"Simulation complete. Removed {len(node_ids_to_remove) - len(missing_nodes)} actual nodes. "
        f"Resulting graph has {perturbed_G.number_of_nodes()} nodes and {perturbed_G.number_of_edges()} edges."
    )

    return perturbed_G
