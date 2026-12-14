"""
src/analysis/centrality.py
===========================
NetworkX centrality computation for road network nodes.

Metrics:
  • Betweenness centrality — how often a node sits on shortest paths
    → Identifies critical junctions; removing them maximally disrupts traffic
  • Closeness centrality   — average inverse distance to all others
    → Identifies nodes most accessible to the rest of the network
  • Eigenvector centrality — importance by neighbour importance
    → Identifies nodes in highly-connected subregions

Performance notes:
  Betweenness on a 100k-node graph is O(VE). We use parallel computation
  via nx.betweenness_centrality with sample-based approximation for speed.
"""

from __future__ import annotations

from typing import Callable

import networkx as nx
import numpy as np

from src.utils.logger import get_logger

log = get_logger(__name__, component="centrality")


class CentralityAnalyser:
    """
    Computes centrality metrics for a road network graph.

    Usage:
        analyser = CentralityAnalyser(G)
        scores = analyser.compute(metric="betweenness")
        analyser.annotate_graph(G, scores, key="betweenness")
    """

    _METRIC_MAP: dict[str, Callable] = {}   # filled below

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G
        # Use undirected for centrality (all roads are traversable both ways)
        self._undirected = nx.Graph(G)

    def compute(
        self,
        metric: str = "betweenness",
        normalise: bool = True,
        sample_k: int | None = 500,
    ) -> dict[str, float]:
        """
        Compute centrality scores for all nodes.

        Args:
            metric:     "betweenness" | "closeness" | "eigenvector"
            normalise:  normalise scores to [0, 1]
            sample_k:   for betweenness: sample k nodes for approximation
                        (None = exact, slow on large graphs)

        Returns:
            dict mapping node_id → float score
        """
        log.info("computing_centrality", metric=metric, n_nodes=self.G.number_of_nodes())

        if self.G.number_of_nodes() == 0:
            return {}

        if metric == "betweenness":
            k = sample_k
            if k is not None:
                k = min(k, self.G.number_of_nodes())
            scores = self._betweenness(sample_k=k, normalise=normalise)
        elif metric == "closeness":
            scores = self._closeness(normalise=normalise)
        elif metric == "eigenvector":
            scores = self._eigenvector(normalise=normalise)
        else:
            raise ValueError(f"Unknown metric: {metric}. Use betweenness, closeness, eigenvector")

        log.info(
            "centrality_done",
            metric=metric,
            max_score=max(scores.values(), default=0),
            min_score=min(scores.values(), default=0),
        )
        return scores

    def annotate_graph(
        self, scores: dict[str, float], key: str = "betweenness"
    ) -> None:
        """Write centrality scores back into graph node attributes."""
        nx.set_node_attributes(self.G, scores, name=key)

    def compute_all(self) -> dict[str, dict[str, float]]:
        """Compute all three centrality metrics in one call."""
        return {
            "betweenness": self.compute("betweenness"),
            "closeness": self.compute("closeness"),
            "eigenvector": self.compute("eigenvector"),
        }

    # ── Private methods ───────────────────────────────────────────────────────

    def _betweenness(
        self, sample_k: int | None, normalise: bool
    ) -> dict[str, float]:
        """
        Approximate betweenness centrality.
        sample_k=None → exact O(VE); sample_k=500 → ~2 min on 100k node graph
        """
        return nx.betweenness_centrality(
            self._undirected,
            k=sample_k,
            normalized=normalise,
            weight="weight",
            seed=42,
        )

    def _closeness(self, normalise: bool) -> dict[str, float]:
        return nx.closeness_centrality(self._undirected, wf_improved=normalise)

    def _eigenvector(self, normalise: bool) -> dict[str, float]:
        try:
            scores = nx.eigenvector_centrality_numpy(self._undirected, weight="weight")
            if normalise:
                max_v = max(scores.values(), default=1.0)
                scores = {k: v / max_v for k, v in scores.items()}
            return scores
        except Exception as exc:
            log.warning("eigenvector_failed_using_degree", error=str(exc))
            # Fallback: degree centrality
            return nx.degree_centrality(self._undirected)
