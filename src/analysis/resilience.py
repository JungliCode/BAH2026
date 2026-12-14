"""
src/analysis/resilience.py
===========================
Algebraic and topological resilience metrics for the road network.

Metrics computed:
  • Fiedler value (algebraic connectivity λ₂) — robustness to disconnection
  • Giant component ratio — fraction of nodes in largest component
  • Connectivity ratio — ratio of reachable node pairs
  • Average clustering coefficient — local redundancy
  • Network efficiency — global & local

The Fiedler value is the most important single metric:
  λ₂ → 0 means the graph is on the verge of disconnecting
  λ₂ > 0.01 is considered acceptable for an urban road network
"""

from __future__ import annotations

import warnings
from dataclasses import asdict, dataclass
from typing import Optional

import networkx as nx
import numpy as np
from scipy.sparse.linalg import eigsh

from src.config.constants import FIEDLER_WARN_THRESHOLD
from src.utils.logger import get_logger

log = get_logger(__name__, component="resilience")


@dataclass
class ResilienceReport:
    """All resilience metrics for the road network at a given state."""

    fiedler_value: float             # λ₂ — algebraic connectivity
    giant_component_ratio: float     # |largest_cc| / |V|
    connectivity_ratio: float        # reachable pairs / total pairs
    n_components: int                # number of weakly connected components
    avg_clustering: float            # average clustering coefficient
    global_efficiency: float         # avg inverse shortest path length
    n_nodes: int
    n_edges: int
    alert: Optional[str] = None      # human-readable warning if unhealthy

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def is_healthy(self) -> bool:
        return (
            self.fiedler_value >= FIEDLER_WARN_THRESHOLD
            and self.giant_component_ratio >= 0.95
            and self.n_components <= 3
        )


class ResilienceAnalyser:
    """
    Computes all resilience metrics for a NetworkX MultiDiGraph.

    Key design decision:
    - Converts MultiDiGraph → undirected Graph for spectral analysis
      (Laplacian eigenvalues need an undirected graph)
    - Uses sparse eigensolver (ARPACK via scipy) for large networks
    - Handles disconnected graphs gracefully (Fiedler = 0 if disconnected)
    """

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G
        self._undirected: nx.Graph = nx.Graph(G)   # collapse multi-edges + directions

    # ── Main Entry Point ──────────────────────────────────────────────────────

    def compute(self) -> ResilienceReport:
        """Compute and return the full ResilienceReport."""
        n_nodes = self.G.number_of_nodes()
        log.info("computing_resilience", n_nodes=n_nodes)

        if n_nodes == 0:
            return ResilienceReport(
                fiedler_value=0.0,
                giant_component_ratio=0.0,
                connectivity_ratio=0.0,
                n_components=0,
                avg_clustering=0.0,
                global_efficiency=0.0,
                n_nodes=0,
                n_edges=0,
                alert="No road network loaded yet. Extract a region on the map or upload an image.",
            )

        fiedler = self._fiedler_value()
        gcc_ratio = self._giant_component_ratio()
        conn_ratio = self._connectivity_ratio()
        n_components = nx.number_weakly_connected_components(self.G)
        avg_clust = nx.average_clustering(self._undirected)
        efficiency = self._global_efficiency()

        # Generate alert if unhealthy
        alert = None
        if fiedler < FIEDLER_WARN_THRESHOLD:
            alert = (
                f"⚠ CRITICAL: Fiedler value {fiedler:.4f} < {FIEDLER_WARN_THRESHOLD}. "
                "Network is near disconnection. Prioritise highlighted bridges."
            )
            log.warning("low_fiedler_value", fiedler=fiedler, threshold=FIEDLER_WARN_THRESHOLD)

        report = ResilienceReport(
            fiedler_value=fiedler,
            giant_component_ratio=gcc_ratio,
            connectivity_ratio=conn_ratio,
            n_components=n_components,
            avg_clustering=avg_clust,
            global_efficiency=efficiency,
            n_nodes=self.G.number_of_nodes(),
            n_edges=self.G.number_of_edges(),
            alert=alert,
        )
        log.info("resilience_computed", **report.to_dict())
        return report

    # ── Fiedler Value ─────────────────────────────────────────────────────────

    def _fiedler_value(self) -> float:
        """
        Compute the algebraic connectivity (second smallest Laplacian eigenvalue).
        Returns 0.0 for disconnected graphs.
        """
        if self._undirected.number_of_nodes() < 2:
            return 0.0

        if not nx.is_connected(self._undirected):
            log.warning("graph_disconnected_fiedler_zero")
            return 0.0

        try:
            L = nx.laplacian_matrix(self._undirected).astype(float)
            # Use sparse eigensolver: get 2 smallest eigenvalues
            eigenvalues = eigsh(L, k=2, which="SM", return_eigenvectors=False, tol=1e-4)
            fiedler = float(sorted(eigenvalues)[1])
            return max(fiedler, 0.0)   # numerical noise guard
        except Exception as exc:
            log.warning("fiedler_computation_failed", error=str(exc))
            return 0.0

    # ── Giant Component ───────────────────────────────────────────────────────

    def _giant_component_ratio(self) -> float:
        """Fraction of nodes in the largest weakly connected component."""
        n = self.G.number_of_nodes()
        if n == 0:
            return 0.0
        largest = max(nx.weakly_connected_components(self.G), key=len)
        return len(largest) / n

    # ── Connectivity Ratio ────────────────────────────────────────────────────

    def _connectivity_ratio(self) -> float:
        """Fraction of node pairs that are mutually reachable (undirected)."""
        n = self._undirected.number_of_nodes()
        if n < 2:
            return 1.0
        reachable = sum(
            len(c) * (len(c) - 1)
            for c in nx.connected_components(self._undirected)
        )
        total = n * (n - 1)
        return reachable / total

    # ── Global Efficiency ─────────────────────────────────────────────────────

    def _global_efficiency(self, sample_size: int = 500) -> float:
        """
        Approximate global efficiency on large graphs by sampling node pairs.
        Full computation is O(V²) — too slow for Bengaluru (~100k nodes).
        """
        nodes = list(self._undirected.nodes())
        n = len(nodes)
        if n < 2:
            return 0.0

        rng = np.random.default_rng(42)
        sample = rng.choice(n, size=min(sample_size, n), replace=False)

        total_inv_dist = 0.0
        pair_count = 0

        for i in sample:
            lengths = nx.single_source_shortest_path_length(
                self._undirected, nodes[i], cutoff=None
            )
            for j, dist in lengths.items():
                if j != nodes[i] and dist > 0:
                    total_inv_dist += 1.0 / dist
                    pair_count += 1

        if pair_count == 0:
            return 0.0
        return total_inv_dist / pair_count
