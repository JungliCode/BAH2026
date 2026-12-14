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
        max_dist_m: float = 900.0,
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

        fiedler_before, v2 = compute_fiedler_pair(lcc, weight_attr="conductance")
        coords_map, is_cartesian = self._node_coords(lcc)
        nodes = list(coords_map.keys())
        n_coords = len(nodes)
        if n_coords < 4:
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
        pairs = tree.query_pairs(r=max_d, output_type="ndarray")

        idx_u = np.empty(0, dtype=np.int64)
        idx_v = np.empty(0, dtype=np.int64)
        dists = np.empty(0, dtype=np.float64)

        if pairs.size > 0:
            iu = pairs[:, 0].astype(np.int64, copy=False)
            iv = pairs[:, 1].astype(np.int64, copy=False)
            raw_dists = np.hypot(pts_m[iu, 0] - pts_m[iv, 0], pts_m[iu, 1] - pts_m[iv, 1])
            keep = raw_dists >= min_d
            iu, iv, raw_dists = iu[keep], iv[keep], raw_dists[keep]

            if iu.size > 0:
                node_to_idx = {node: idx for idx, node in enumerate(nodes)}
                existing_keys = np.array(
                    sorted({
                        min(a, b) * n_coords + max(a, b)
                        for u_e, v_e in lcc.edges()
                        if u_e in node_to_idx and v_e in node_to_idx
                        for a, b in ((node_to_idx[u_e], node_to_idx[v_e]),)
                    }),
                    dtype=np.int64,
                )
                if existing_keys.size > 0:
                    pair_keys = iu * n_coords + iv
                    non_edge = ~np.isin(pair_keys, existing_keys)
                    iu, iv, raw_dists = iu[non_edge], iv[non_edge], raw_dists[non_edge]

            idx_u, idx_v, dists = iu, iv, raw_dists

        recommended_links: list[dict[str, Any]] = []
        lcc_work = lcc.copy()
        cur_fiedler = fiedler_before
        available = np.ones(dists.size, dtype=bool)
        safe_dists = np.maximum(dists, 1.0)

        for _ in range(min(budget_k, int(dists.size))):
            if not v2 or not np.any(available):
                break

            v2_arr = np.array([v2.get(node, 0.0) for node in nodes], dtype=np.float64)
            diff = v2_arr[idx_u] - v2_arr[idx_v]
            scores = np.where(available, (diff * diff) / safe_dists, -1.0)
            best_idx = int(np.argmax(scores))
            best_score = float(scores[best_idx])
            if best_score <= 0.0:
                break

            available[best_idx] = False
            u = nodes[int(idx_u[best_idx])]
            v = nodes[int(idx_v[best_idx])]
            dist = float(dists[best_idx])
            cond = median_w / max(dist, 1.0)
            lcc_work.add_edge(u, v, weight=dist, conductance=cond)
            new_fiedler, v2 = compute_fiedler_pair(lcc_work, weight_attr="conductance")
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

        bridges = sorted(
            nx.bridges(lcc),
            key=lambda e: float(lcc[e[0]][e[1]].get("weight", 0.0)),
            reverse=True,
        )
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
