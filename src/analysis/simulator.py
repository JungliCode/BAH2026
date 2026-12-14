"""
src/analysis/simulator.py
==========================
Road network stress simulation — node/edge ablation, Motter-Lai cascading
failures with BPR congestion feedback, and Schneider percolation robustness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generator, Optional

import networkx as nx
import numpy as np
import shapely.wkt

from src.analysis.resilience import ResilienceAnalyser, ResilienceReport
from src.analysis.spectral import build_conductance_graph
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


@dataclass
class CascadeResult:
    """Result of a Motter-Lai capacitated cascading failure simulation."""
    trigger_node: str
    tolerance_alpha: float
    waves: list[list[str]]
    total_failed_nodes: int
    cascade_failed_nodes: list[str]
    fiedler_before: float
    fiedler_after: float
    lcc_ratio_before: float
    lcc_ratio_after: float
    efficiency_before: float
    efficiency_after: float
    congested_edges_count: int


class NetworkSimulator:
    """
    Simulates static failures, capacitated cascading overloads (Motter-Lai),
    and percolation robustness curves on the road network.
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
        """Simulate removing a single node (junction) and measure network impact."""
        if node_id not in self.G:
            raise ValueError(f"Node '{node_id}' not found in graph")

        neighbors = sorted(
            set(list(self.G.successors(node_id)) + list(self.G.predecessors(node_id))),
            key=lambda n: self.G.degree(n),
            reverse=True,
        )

        G_damaged = self.G.copy()
        G_damaged.remove_node(node_id)

        result = self._compare(
            G_damaged=G_damaged,
            removed=node_id,
            removal_type="node",
        )

        if compute_rerouting and len(neighbors) >= 2:
            for idx in range(min(len(neighbors) - 1, 3)):
                u, v = neighbors[idx], neighbors[idx + 1]
                try:
                    path = nx.shortest_path(G_damaged, u, v, weight="weight")
                    result.rerouting_paths["bypass"] = self._extract_path_coords(
                        G_damaged, path
                    )
                    break
                except nx.NetworkXNoPath:
                    continue

        return result

    # ── Edge Closure ──────────────────────────────────────────────────────────

    def close_edge(self, u: str, v: str) -> SimulationResult:
        """Simulate closing a road segment (u → v)."""
        if not self.G.has_edge(u, v):
            raise ValueError(f"Edge {u} → {v} not found in graph")

        G_damaged = self.G.copy()
        G_damaged.remove_edge(u, v)
        if G_damaged.has_edge(v, u):
            G_damaged.remove_edge(v, u)

        return self._compare(
            G_damaged=G_damaged,
            removed=f"{u}→{v}",
            removal_type="edge",
        )

    # ── Motter-Lai Cascading Overload Simulation ──────────────────────────────

    def simulate_cascade(
        self,
        trigger_node: str,
        alpha: float = 0.35,
        max_waves: int = 6,
    ) -> CascadeResult:
        """
        Motter-Lai capacitated cascading failure model with BPR congestion penalty.

        Each node has baseline load L_i (betweenness centrality) and capacity
        C_i = (1 + alpha) * L_i. When `trigger_node` fails, traffic reroutes;
        overloaded nodes (L'_i > C_i) fail in subsequent waves and edge travel
        weights degrade via BPR delay t = t_0 * (1 + 0.15 * (V/C)^4).
        """
        if trigger_node not in self.G:
            raise ValueError(f"Node '{trigger_node}' not found in graph")
        if alpha < 0:
            raise ValueError("Tolerance alpha must be non-negative")

        U, _ = build_conductance_graph(self.G)
        n_total = U.number_of_nodes()
        sample_k = min(75, n_total) if n_total > 75 else None

        base_node_load = nx.betweenness_centrality(
            U, k=sample_k, weight="weight", normalized=True, seed=42
        )
        base_edge_load = nx.edge_betweenness_centrality(
            U, k=sample_k, weight="weight", normalized=True, seed=42
        )

        min_cap = max(
            float(np.percentile(list(base_node_load.values()), 25)) if base_node_load else 0.0,
            1e-5,
        )
        node_capacity = {
            n: (1.0 + alpha) * max(load, min_cap)
            for n, load in base_node_load.items()
        }
        edge_capacity = {
            tuple(sorted((u, v))): (1.0 + alpha) * max(load, 1e-5)
            for (u, v), load in base_edge_load.items()
        }

        G_sim = self.G.copy()
        U_sim = U.copy()
        G_sim.remove_node(trigger_node)
        U_sim.remove_node(trigger_node)

        waves: list[list[str]] = [[trigger_node]]
        cascade_failed: list[str] = []
        congested_edges = 0

        for _ in range(max_waves):
            if U_sim.number_of_nodes() < 3 or U_sim.number_of_edges() == 0:
                break

            k_cur = min(75, U_sim.number_of_nodes()) if U_sim.number_of_nodes() > 75 else None
            cur_node_load = nx.betweenness_centrality(
                U_sim, k=k_cur, weight="weight", normalized=True, seed=42
            )
            cur_edge_load = nx.edge_betweenness_centrality(
                U_sim, k=k_cur, weight="weight", normalized=True, seed=42
            )

            congested_edges = 0
            for (u, v), load in cur_edge_load.items():
                cap = edge_capacity.get(tuple(sorted((u, v))), 1.0)
                vc_ratio = load / max(cap, 1e-6)
                if vc_ratio > 1.0:
                    congested_edges += 1
                bpr_mult = 1.0 + 0.15 * min(vc_ratio, 3.0) ** 4
                if U_sim.has_edge(u, v):
                    U_sim[u][v]["weight"] *= bpr_mult

            overloaded = [
                n for n, load in cur_node_load.items()
                if load > node_capacity.get(n, float("inf"))
            ]
            if not overloaded:
                break

            waves.append(overloaded)
            cascade_failed.extend(overloaded)
            G_sim.remove_nodes_from(overloaded)
            U_sim.remove_nodes_from(overloaded)

        after = ResilienceAnalyser(G_sim).compute()
        return CascadeResult(
            trigger_node=trigger_node,
            tolerance_alpha=alpha,
            waves=waves,
            total_failed_nodes=1 + len(cascade_failed),
            cascade_failed_nodes=cascade_failed,
            fiedler_before=self.baseline.fiedler_value,
            fiedler_after=after.fiedler_value,
            lcc_ratio_before=self.baseline.giant_component_ratio,
            lcc_ratio_after=after.giant_component_ratio,
            efficiency_before=self.baseline.global_efficiency,
            efficiency_after=after.global_efficiency,
            congested_edges_count=congested_edges,
        )

    # ── Percolation Robustness Curve ──────────────────────────────────────────

    def percolation_curve(
        self,
        steps: int = 10,
        strategy: str = "targeted",
    ) -> dict:
        """
        Compute the Schneider Percolation Robustness Index:
            R = (1 / N) * sum_{q} LCC_ratio(q)
        Removes up to 50% of nodes sequentially by betweenness ("targeted")
        or randomly ("random").
        """
        U, _ = build_conductance_graph(self.G)
        n = U.number_of_nodes()
        if n < 2:
            return {"robustness_r": 0.0, "strategy": strategy, "curve": []}

        if strategy == "targeted":
            k_sample = min(150, n) if n > 150 else None
            scores = nx.betweenness_centrality(U, k=k_sample, weight="weight", seed=42)
            ordered = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        else:
            rng = np.random.default_rng(42)
            ordered = list(U.nodes())
            rng.shuffle(ordered)

        max_remove = max(1, int(n * 0.5))
        step_size = max(1, max_remove // max(steps, 1))
        G_cur = self.G.copy()

        if self._baseline is not None:
            lcc_ratio_0 = self._baseline.giant_component_ratio
        else:
            largest_0 = max(nx.weakly_connected_components(self.G), key=len)
            lcc_ratio_0 = len(largest_0) / n

        curve: list[dict] = [{
            "removed_fraction": 0.0,
            "removed_count": 0,
            "lcc_ratio": lcc_ratio_0,
        }]
        lcc_sum = lcc_ratio_0
        removed_total = 0

        for start in range(0, max_remove, step_size):
            batch = ordered[start : start + step_size]
            if not batch:
                break
            G_cur.remove_nodes_from(batch)
            removed_total += len(batch)
            if G_cur.number_of_nodes() == 0:
                lcc_ratio = 0.0
            else:
                largest = max(nx.weakly_connected_components(G_cur), key=len)
                lcc_ratio = len(largest) / n
            lcc_sum += lcc_ratio
            curve.append({
                "removed_fraction": round(removed_total / n, 4),
                "removed_count": removed_total,
                "lcc_ratio": round(lcc_ratio, 4),
            })

        robustness_r = float(lcc_sum / len(curve))
        return {
            "robustness_r": round(robustness_r, 4),
            "strategy": strategy,
            "curve": curve,
        }

    # ── Batch Simulation ──────────────────────────────────────────────────────

    def simulate_top_n(
        self, node_ids: list[str], n: int = 20
    ) -> Generator[SimulationResult, None, None]:
        """Simulate removing each of the top-N nodes, yielding results one by one."""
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
    ) -> SimulationResult:
        """Compute before/after weighted resilience delta."""
        after = ResilienceAnalyser(G_damaged).compute()

        avg_before = self._sample_avg_path_length(self.G)
        avg_after = self._sample_avg_path_length(G_damaged)
        increase_pct = (
            (avg_after - avg_before) / (avg_before + 1e-8) * 100
            if avg_before > 0
            else 0.0
        )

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
            disconnected = [
                n for n in G_damaged.nodes()
                if before_cc.get(n, -1) != after_cc.get(n, -2)
            ][:50]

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
        G: nx.MultiDiGraph, sample_size: int = 120, seed: int = 42
    ) -> float:
        """Weighted sample-based average shortest path length."""
        undirected, _ = build_conductance_graph(G)
        nodes = list(undirected.nodes())
        n = len(nodes)
        if n < 2:
            return 0.0

        rng = np.random.default_rng(seed)
        sample_nodes = rng.choice(nodes, size=min(sample_size, n), replace=False).tolist()

        lengths: list[float] = []
        for src in sample_nodes:
            try:
                sp = nx.single_source_dijkstra_path_length(undirected, src, weight="weight")
                lengths.extend(v for k, v in sp.items() if k != src and v > 0)
            except Exception:
                pass

        return float(np.mean(lengths)) if lengths else 0.0

    @staticmethod
    def _extract_path_coords(
        G: nx.MultiDiGraph, path: list[str]
    ) -> list[tuple[float, float]]:
        """Extract ordered (lat, lon) points along a node path safely."""
        coords: list[tuple[float, float]] = []
        for i in range(len(path) - 1):
            n1, n2 = path[i], path[i + 1]
            edge_data = G.get_edge_data(n1, n2)
            if edge_data:
                best_edge = min(
                    edge_data.values(), key=lambda x: x.get("weight", float("inf"))
                )
                geom_wkt = best_edge.get("geometry")
                if isinstance(geom_wkt, str) and geom_wkt.startswith("LINESTRING"):
                    try:
                        line = shapely.wkt.loads(geom_wkt)
                        coords.extend((float(lat), float(lon)) for lon, lat in line.coords)
                        continue
                    except Exception:
                        pass
            coords.append(NetworkSimulator._node_latlon(G, n1))
        if path:
            coords.append(NetworkSimulator._node_latlon(G, path[-1]))
        return coords

    @staticmethod
    def _node_latlon(G: nx.MultiDiGraph, node_id: str) -> tuple[float, float]:
        d = G.nodes.get(node_id, {})
        lat = d.get("y", d.get("lat"))
        lon = d.get("x", d.get("lon"))
        if lat is not None and lon is not None:
            return float(lat), float(lon)
        if "," in str(node_id):
            parts = str(node_id).split(",")
            return float(parts[0]), float(parts[1])
        return 0.0, 0.0
