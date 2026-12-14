"""
src/analysis/resilience.py
===========================
Algebraic and topological resilience metrics for the road network.

Metrics computed:
  • Fiedler value (algebraic connectivity λ₂) — robustness to disconnection
  • LCC Fiedler value — conductance-weighted λ₂ of the Largest Connected Component
  • Giant component ratio — fraction of nodes in largest component
  • Connectivity ratio — ratio of reachable node pairs
  • Average clustering coefficient — local redundancy
  • Weighted global efficiency — normalised inverse shortest-path efficiency
  • Articulation points count — single-point-of-failure junctions
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional

import networkx as nx
import numpy as np

from src.analysis.spectral import (
    build_conductance_graph,
    compute_fiedler_pair,
    largest_connected_subgraph,
)
from src.config.constants import FIEDLER_WARN_THRESHOLD
from src.utils.logger import get_logger

log = get_logger(__name__, component="resilience")


@dataclass
class ResilienceReport:
    """All resilience metrics for the road network at a given state."""

    fiedler_value: float             # λ₂ — global algebraic connectivity (0 if disconnected)
    giant_component_ratio: float     # |largest_cc| / |V|
    connectivity_ratio: float        # reachable pairs / total pairs
    n_components: int                # number of weakly connected components
    avg_clustering: float            # average clustering coefficient
    global_efficiency: float         # weighted Latora-Marchiori global efficiency
    n_nodes: int
    n_edges: int
    alert: Optional[str] = None      # human-readable warning if unhealthy
    lcc_fiedler_value: float = 0.0   # conductance-weighted λ₂ on LCC
    articulation_points_count: int = 0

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

    Key design decisions:
    - Converts MultiDiGraph → conductance-weighted undirected Graph
    - Global `fiedler_value` is 0.0 when disconnected, while `lcc_fiedler_value`
      preserves spectral sensitivity on the Largest Connected Component
    - Global efficiency uses weighted Dijkstra normalised by median edge weight
      so unreachable pairs correctly contribute 0.0
    """

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G
        self._undirected, self._median_weight = build_conductance_graph(G)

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
                lcc_fiedler_value=0.0,
                articulation_points_count=0,
            )

        fiedler = self._fiedler_value()
        lcc_fiedler = self._lcc_fiedler_value() if not nx.is_connected(self._undirected) else fiedler
        gcc_ratio = self._giant_component_ratio()
        conn_ratio = self._connectivity_ratio()
        n_components = nx.number_weakly_connected_components(self.G)
        avg_clust = nx.average_clustering(self._undirected)
        efficiency = self._global_efficiency()
        art_count = sum(1 for _ in nx.articulation_points(self._undirected))

        alert = None
        if fiedler < FIEDLER_WARN_THRESHOLD:
            alert = (
                f"⚠ CRITICAL: Fiedler value {fiedler:.4f} < {FIEDLER_WARN_THRESHOLD} "
                f"(LCC λ₂={lcc_fiedler:.4f}, {art_count} articulation points). "
                "Network is near disconnection. Prioritise highlighted bridges."
            )
            log.warning(
                "low_fiedler_value",
                fiedler=fiedler,
                lcc_fiedler=lcc_fiedler,
                threshold=FIEDLER_WARN_THRESHOLD,
            )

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
            lcc_fiedler_value=lcc_fiedler,
            articulation_points_count=art_count,
        )
        log.info("resilience_computed", **report.to_dict())
        return report

    # ── Fiedler Value ─────────────────────────────────────────────────────────

    def _fiedler_value(self) -> float:
        """
        Compute the conductance-weighted algebraic connectivity (λ₂).
        Returns 0.0 for disconnected graphs.
        """
        if self._undirected.number_of_nodes() < 2:
            return 0.0

        if not nx.is_connected(self._undirected):
            log.warning("graph_disconnected_fiedler_zero")
            return 0.0

        val, _ = compute_fiedler_pair(self._undirected, weight_attr="conductance")
        return val

    def _lcc_fiedler_value(self) -> float:
        """Compute conductance-weighted λ₂ on the Largest Connected Component."""
        lcc = largest_connected_subgraph(self._undirected)
        if lcc.number_of_nodes() < 2:
            return 0.0
        val, _ = compute_fiedler_pair(lcc, weight_attr="conductance")
        return val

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

    def _global_efficiency(self, sample_size: int = 300) -> float:
        """
        Approximate weighted Latora-Marchiori global efficiency by sampling sources:
            E(G) = 1 / (|S| * (N - 1)) * sum_{i in S, j != i} min(1, w_med / d_w(i, j))
        Unreachable pairs contribute 0.0.
        """
        nodes = list(self._undirected.nodes())
        n = len(nodes)
        if n < 2:
            return 0.0

        rng = np.random.default_rng(42)
        sample = rng.choice(n, size=min(sample_size, n), replace=False)

        total_inv_dist = 0.0
        for i in sample:
            lengths = nx.single_source_dijkstra_path_length(
                self._undirected, nodes[i], weight="weight"
            )
            for j, dist in lengths.items():
                if j != nodes[i] and dist > 0:
                    total_inv_dist += min(1.0, self._median_weight / dist)

        total_pairs = len(sample) * (n - 1)
        return float(total_inv_dist / total_pairs) if total_pairs > 0 else 0.0
