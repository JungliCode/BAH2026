"""
src/phase3/models.py
====================
Shared data models and type definitions for Phase III.

These strongly typed dataclasses ensure robust data passing between
independent modules (e.g., Graph Preparation, Criticality Analysis).
"""

from dataclasses import dataclass
from typing import Any


@dataclass
class GatekeeperNode:
    """
    Represents a node ranked by its centrality score.
    """

    node_id: Any
    betweenness_score: float
    rank: int


@dataclass
class NetworkMetrics:
    """
    Metrics computed for a graph (baseline or perturbed).
    """

    is_connected: bool
    num_connected_components: int
    average_shortest_path_length: float
    # Global network efficiency is mathematically robust for disconnected graphs
    global_network_efficiency: float


@dataclass
class ResilienceMetrics:
    """
    Evaluation of the network's resilience, comparing a perturbed state
    against the baseline state.
    """

    required_resilience_index: float
    global_efficiency_ratio: float
    baseline_average_path: float
    perturbed_average_path: float
    baseline_efficiency: float
    perturbed_efficiency: float


@dataclass
class SimulationResult:
    """
    Holds the full outcome of a single node ablation simulation.
    """

    removed_nodes: list[Any]
    perturbed_metrics: NetworkMetrics
    resilience: ResilienceMetrics
