"""
src/analysis/optimizer.py
==========================
Prescriptive network reinforcement optimizer (Ghosh & Boyd, 2006).

Given a road network graph and a budget K, greedily recommends the top-K
new road links (and bridge reinforcements) that maximize algebraic
connectivity (Fiedler value λ₂):
    score(u, v) = (v₂[u] - v₂[v])² / max(distance_m(u, v), 1.0)
where v₂ is the Fiedler eigenvector of the conductance-weighted LCC Laplacian.
"""

from __future__ import annotations

import math
from typing import Any

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree

from src.analysis.spectral import (
    build_conductance_graph,
    compute_fiedler_pair,
    largest_connected_subgraph,
)
from src.utils.logger import get_logger

log = get_logger(__name__, component="optimizer")


class NetworkOptimizer:
    """Recommends top-K resilient link additions and bridge reinforcements."""

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G

    def recommend_upgrades(
        self,
        budget_k: int = 5,
        min_dist_m: float = 40.0,
        max_dist_m: float = 1500.0,
    ) -> dict[str, Any]:
        """
        Greedily find up to `budget_k` candidate link additions maximizing λ₂
        plus top bridge edges lacking redundant parallel paths.
        """
        U, median_w = build_conductance_graph(self.G)
        lcc = largest_connected_subgraph(U)
        n = lcc.number_of_nodes()

        if n < 4:
            return {
                "fiedler_before": 0.0,
                "fiedler_after": 0.0,
                "fiedler_gain_pct": 0.0,
                "recommended_links": [],
                "bridge_reinforcements": [],
            }

        fiedler_before, _ = compute_fiedler_pair(lcc, weight_attr="conductance")
        coords_map, is_cartesian = self._node_coords(lcc)
        nodes = list(coords_map.keys())
        if len(nodes) < 4:
            return {
                "fiedler_before": fiedler_before,
                "fiedler_after": fiedler_before,
                "fiedler_gain_pct": 0.0,
                "recommended_links": [],
                "bridge_reinforcements": [],
            }

        pts_m = self._to_metric_array(nodes, coords_map, is_cartesian)
        if is_cartesian:
            min_d, max_d = 15.0, 250.0
        else:
            min_d, max_d = min_dist_m, max_dist_m

        tree = cKDTree(pts_m)
        candidate_pairs = tree.query_pairs(r=max_d)

        filtered_pairs: list[tuple[int, int, float]] = []
        for i, j in candidate_pairs:
            u, v = nodes[i], nodes[j]
            if lcc.has_edge(u, v):
                continue
            dist = float(np.linalg.norm(pts_m[i] - pts_m[j]))
            if dist >= min_d:
                filtered_pairs.append((i, j, dist))

        recommended_links: list[dict[str, Any]] = []
        lcc_work = lcc.copy()
        cur_fiedler = fiedler_before

        for _ in range(min(budget_k, len(filtered_pairs))):
            _, v2 = compute_fiedler_pair(lcc_work, weight_attr="conductance")
            if not v2:
                break

            best_score = -1.0
            best_pair: tuple[str, str, float] | None = None
            for i, j, dist in filtered_pairs:
                u, v = nodes[i], nodes[j]
                if lcc_work.has_edge(u, v):
                    continue
                diff = v2.get(u, 0.0) - v2.get(v, 0.0)
                score = (diff * diff) / max(dist, 1.0)
                if score > best_score:
                    best_score = score
                    best_pair = (u, v, dist)

            if best_pair is None or best_score <= 0:
                break

            u, v, dist = best_pair
            cond = median_w / max(dist, 1.0)
            lcc_work.add_edge(u, v, weight=dist, conductance=cond)
            new_fiedler, _ = compute_fiedler_pair(lcc_work, weight_attr="conductance")
            gain = max(new_fiedler - cur_fiedler, 0.0)

            u_lat, u_lon = coords_map[u]
            v_lat, v_lon = coords_map[v]
            recommended_links.append({
                "u": u,
                "v": v,
                "u_coords": [u_lat, u_lon],
                "v_coords": [v_lat, v_lon],
                "distance_m": round(dist, 1),
                "spectral_score": round(best_score, 6),
                "estimated_fiedler_gain": round(gain, 6),
                "reason": "Spectral bypass maximizing algebraic connectivity (Ghosh-Boyd)",
            })
            cur_fiedler = new_fiedler

        bridges = list(nx.bridges(lcc))
        bridge_reinforcements: list[dict[str, Any]] = []
        for u, v in bridges[: min(budget_k, len(bridges))]:
            if u not in coords_map or v not in coords_map:
                continue
            u_lat, u_lon = coords_map[u]
            v_lat, v_lon = coords_map[v]
            edge_w = float(lcc[u][v].get("weight", 0.0))
            bridge_reinforcements.append({
                "u": u,
                "v": v,
                "u_coords": [u_lat, u_lon],
                "v_coords": [v_lat, v_lon],
                "weight": round(edge_w, 1),
                "reason": "Graph cut-edge (bridge): single failure disconnects network",
            })

        gain_pct = (
            ((cur_fiedler - fiedler_before) / fiedler_before) * 100.0
            if fiedler_before > 1e-8
            else 0.0
        )

        return {
            "fiedler_before": round(fiedler_before, 6),
            "fiedler_after": round(cur_fiedler, 6),
            "fiedler_gain_pct": round(gain_pct, 2),
            "recommended_links": recommended_links,
            "bridge_reinforcements": bridge_reinforcements,
        }

    @staticmethod
    def _node_coords(G: nx.Graph) -> tuple[dict[Any, tuple[float, float]], bool]:
        coords: dict[Any, tuple[float, float]] = {}
        is_cartesian = False
        for node_id, d in G.nodes(data=True):
            lat = d.get("y", d.get("lat"))
            lon = d.get("x", d.get("lon"))
            if lat is None or lon is None:
                if "," in str(node_id):
                    try:
                        p = str(node_id).split(",")
                        lat, lon = float(p[0]), float(p[1])
                    except Exception:
                        continue
                else:
                    continue
            lat_f, lon_f = float(lat), float(lon)
            if abs(lat_f) > 90 or abs(lon_f) > 180:
                is_cartesian = True
            coords[node_id] = (lat_f, lon_f)
        return coords, is_cartesian

    @staticmethod
    def _to_metric_array(
        nodes: list[Any],
        coords_map: dict[Any, tuple[float, float]],
        is_cartesian: bool,
    ) -> np.ndarray:
        if is_cartesian:
            return np.array(
                [[coords_map[n][1], coords_map[n][0]] for n in nodes], dtype=np.float64
            )
        mean_lat = float(np.mean([coords_map[n][0] for n in nodes]))
        cos_lat = math.cos(math.radians(mean_lat))
        m_per_deg_lat = 111_320.0
        m_per_deg_lon = 111_320.0 * max(cos_lat, 0.1)
        return np.array(
            [
                [coords_map[n][1] * m_per_deg_lon, coords_map[n][0] * m_per_deg_lat]
                for n in nodes
            ],
            dtype=np.float64,
        )
