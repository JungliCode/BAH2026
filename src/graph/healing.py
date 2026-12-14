"""
src/graph/healing.py
====================
Fast KD-tree topological gap healing across disconnected road components.
"""

from __future__ import annotations

import math
from typing import Any

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree

from src.utils.geo_utils import geodesic_length_m
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_healing")


def heal_graph_components(
    G: nx.MultiDiGraph,
    max_bridge_m: float = 5.0,
) -> int:
    """
    Bridge disconnected components in `G` whose closest nodes lie within
    `max_bridge_m` metres using cKDTree spatial indexing (O(N log N)) and
    Union-Find Kruskal merging, rather than arbitrary per-component nodes.

    Returns the number of bidirectional bridge links added.
    """
    components = list(nx.weakly_connected_components(G))
    if len(components) <= 1:
        return 0

    node_to_comp: dict[Any, int] = {}
    for comp_idx, comp in enumerate(components):
        for n in comp:
            node_to_comp[n] = comp_idx

    nodes = list(G.nodes())
    latlons: list[tuple[float, float]] = []
    valid_nodes: list[Any] = []
    for n in nodes:
        d = G.nodes[n]
        lat = d.get("y", d.get("lat"))
        lon = d.get("x", d.get("lon"))
        if lat is None or lon is None:
            continue
        valid_nodes.append(n)
        latlons.append((float(lat), float(lon)))

    if len(valid_nodes) < 2:
        return 0

    arr = np.array(latlons, dtype=np.float64)
    mean_lat = float(np.mean(arr[:, 0]))
    cos_lat = max(math.cos(math.radians(mean_lat)), 0.1)
    pts_m = np.column_stack([arr[:, 1] * 111_320.0 * cos_lat, arr[:, 0] * 111_320.0])

    tree = cKDTree(pts_m)
    # Slightly pad search radius to avoid cosine projection edge miss, then verify exact geodesic
    pairs = tree.query_pairs(r=max_bridge_m * 1.15)
    if not pairs:
        return 0

    candidates: list[tuple[float, Any, Any]] = []
    for i, j in pairs:
        u, v = valid_nodes[i], valid_nodes[j]
        if node_to_comp[u] == node_to_comp[v]:
            continue
        la1, lo1 = latlons[i]
        la2, lo2 = latlons[j]
        dist_m = geodesic_length_m(la1, lo1, la2, lo2)
        if dist_m <= max_bridge_m:
            candidates.append((dist_m, u, v))

    if not candidates:
        return 0

    candidates.sort(key=lambda x: x[0])
    parent = list(range(len(components)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    bridges_added = 0
    for dist_m, u, v in candidates:
        ru, rv = find(node_to_comp[u]), find(node_to_comp[v])
        if ru == rv:
            continue
        parent[ru] = rv

        du, dv = G.nodes[u], G.nodes[v]
        la1, lo1 = float(du.get("y", du.get("lat", 0.0))), float(du.get("x", du.get("lon", 0.0)))
        la2, lo2 = float(dv.get("y", dv.get("lat", 0.0))), float(dv.get("x", dv.get("lon", 0.0)))
        bridge_attrs = {
            "length_m": dist_m,
            "weight": dist_m * 1.5,
            "highway": "path",
            "width_m": 3.0,
            "osm_id": "gap_bridge",
            "flood_risk_score": 0.5,
            "geometry": f"LINESTRING ({lo1} {la1}, {lo2} {la2})",
        }
        G.add_edge(u, v, **bridge_attrs)
        G.add_edge(v, u, **bridge_attrs)
        bridges_added += 1

    if bridges_added:
        log.info("kdtree_components_healed", bridges_added=bridges_added)
    return bridges_added
