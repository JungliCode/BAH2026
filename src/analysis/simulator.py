"""
src/analysis/simulator.py
==========================
Road network stress simulation — remove nodes/edges, measure impact.

This is the core "what-if" analysis shown in the dashboard's simulation view.
It answers: "If this junction is destroyed / flooded, how much does the
network degrade, and which areas lose connectivity?"

Features:
  • Single node removal simulation
  • Batch simulation (top-N critical nodes)
  • Edge closure simulation (road under repair)
  • Live WebSocket streaming for dashboard (yields results incrementally)
  • Rerouting path computation after removal
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Generator, Optional

import networkx as nx
import shapely.wkt
import numpy as np

from src.analysis.resilience import ResilienceAnalyser, ResilienceReport
from src.utils.logger import get_logger

log = get_logger(__name__, component="simulator")


@dataclass
class SimulationResult:
    """Result of removing a single node or edge from the network."""
    removed: str                         # node ID or "u→v" edge label
    removal_type: str                    # "node" | "edge"
    fiedler_before: float
    fiedler_after: float
    fiedler_drop: float
    n_components_before: int
    n_components_after: int
    avg_path_length_before: float
    avg_path_length_after: float
    path_length_increase_pct: float
    disconnected_nodes: list[str] = field(default_factory=list)
    rerouting_paths: dict[str, list[list[float]]] = field(default_factory=dict)


class NetworkSimulator:
    """
    Simulates the impact of node/edge failures on the road network.

    Usage:
        sim = NetworkSimulator(G)
        result = sim.remove_node("12.9716,77.5946")
        print(result.fiedler_drop)
    """

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G
        self._baseline: Optional[ResilienceReport] = None

    @property
    def baseline(self) -> ResilienceReport:
        if self._baseline is None:
            self._baseline = ResilienceAnalyser(self.G).compute()
        return self._baseline

    # ── Node Removal ──────────────────────────────────────────────────────────

    def remove_node(
        self,
        node_id: str,
        compute_rerouting: bool = True,
    ) -> SimulationResult:
        """
        Simulate removing a single node (junction) and measure network impact.
        """
        if node_id not in self.G:
            raise ValueError(f"Node '{node_id}' not found in graph")

        # Capture neighbors before removing the node
        neighbors = list(set(list(self.G.successors(node_id)) + list(self.G.predecessors(node_id))))

        G_damaged = self.G.copy()
        G_damaged.remove_node(node_id)

        result = self._compare(
            G_damaged=G_damaged,
            removed=node_id,
            removal_type="node",
            compute_rerouting=compute_rerouting,
        )

        # Attempt to compute a local bypass routing
        if compute_rerouting and len(neighbors) >= 2:
            try:
                # find a bypass between the two highest degree neighbors or random
                u, v = neighbors[0], neighbors[1]
                path = nx.shortest_path(G_damaged, u, v, weight='weight')
                
                coords = []
                for i in range(len(path) - 1):
                    n1, n2 = path[i], path[i+1]
                    edge_data = G_damaged.get_edge_data(n1, n2)
                    if edge_data:
                        # Find shortest edge if multiple (MultiDiGraph)
                        best_edge = min(edge_data.values(), key=lambda x: x.get('weight', float('inf')))
                        geom_wkt = best_edge.get("geometry")
                        if geom_wkt:
                            line = shapely.wkt.loads(geom_wkt)
                            # Add all coordinates, swap lon, lat to lat, lon for Leaflet
                            coords.extend([(lat, lon) for lon, lat in line.coords])
                        else:
                            # Fallback if no geometry
                            coords.append(tuple(map(float, n1.split(','))))
                
                if path and len(coords) == 0:
                     coords.append(tuple(map(float, path[-1].split(','))))
                     
                result.rerouting_paths["bypass"] = coords
            except nx.NetworkXNoPath:
                pass
                
        return result

    # ── Edge Closure ──────────────────────────────────────────────────────────

    def close_edge(self, u: str, v: str) -> SimulationResult:
        """Simulate closing a road segment (u → v)."""
        if not self.G.has_edge(u, v):
            raise ValueError(f"Edge {u} → {v} not found in graph")

        G_damaged = self.G.copy()
        G_damaged.remove_edge(u, v)
        G_damaged.remove_edge(v, u)   # bidirectional

        return self._compare(
            G_damaged=G_damaged,
            removed=f"{u}→{v}",
            removal_type="edge",
        )

    # ── Batch Simulation ──────────────────────────────────────────────────────

    def simulate_top_n(
        self, node_ids: list[str], n: int = 20
    ) -> Generator[SimulationResult, None, None]:
        """
        Simulate removing each of the top-N nodes, yielding results one by one.
        Used for streaming to the WebSocket dashboard endpoint.
        """
        for node_id in node_ids[:n]:
            try:
                result = self.remove_node(node_id)
                log.info(
                    "simulation_step",
                    node=node_id,
                    fiedler_drop=f"{result.fiedler_drop:.4f}",
                )
                yield result
            except Exception as exc:
                log.error("simulation_error", node=node_id, error=str(exc))

    # ── Comparison Helpers ────────────────────────────────────────────────────

    def _compare(
        self,
        G_damaged: nx.MultiDiGraph,
        removed: str,
        removal_type: str,
        compute_rerouting: bool = False,
    ) -> SimulationResult:
        """Compute before/after resilience delta."""
        after = ResilienceAnalyser(G_damaged).compute()

        avg_before = self._sample_avg_path_length(self.G)
        avg_after = self._sample_avg_path_length(G_damaged)
        increase_pct = (
            (avg_after - avg_before) / (avg_before + 1e-8) * 100
            if avg_before > 0
            else 0.0
        )

        # Which nodes became disconnected?
        disconnected: list[str] = []
        if after.n_components > self.baseline.n_components:
            before_cc = {
                n: i
                for i, comp in enumerate(nx.weakly_connected_components(self.G))
                for n in comp
            }
            after_cc = {
                n: i
                for i, comp in enumerate(nx.weakly_connected_components(G_damaged))
                for n in comp
            }
            # Nodes that changed component membership
            disconnected = [
                n for n in G_damaged.nodes()
                if before_cc.get(n, -1) != after_cc.get(n, -2)
            ][:50]  # cap at 50

        return SimulationResult(
            removed=removed,
            removal_type=removal_type,
            fiedler_before=self.baseline.fiedler_value,
            fiedler_after=after.fiedler_value,
            fiedler_drop=self.baseline.fiedler_value - after.fiedler_value,
            n_components_before=self.baseline.n_components,
            n_components_after=after.n_components,
            avg_path_length_before=avg_before,
            avg_path_length_after=avg_after,
            path_length_increase_pct=increase_pct,
            disconnected_nodes=disconnected,
        )

    @staticmethod
    def _sample_avg_path_length(
        G: nx.MultiDiGraph, sample_size: int = 200, seed: int = 42
    ) -> float:
        """Sample-based average shortest path length (full O(V²) is too slow)."""
        undirected = nx.Graph(G)
        nodes = list(undirected.nodes())
        n = len(nodes)
        if n < 2:
            return 0.0

        rng = np.random.default_rng(seed)
        sample_nodes = rng.choice(nodes, size=min(sample_size, n), replace=False).tolist()

        lengths: list[float] = []
        for src in sample_nodes:
            try:
                sp = nx.single_source_shortest_path_length(undirected, src)
                lengths.extend(v for k, v in sp.items() if v > 0)
            except Exception:
                pass

        return float(np.mean(lengths)) if lengths else 0.0
