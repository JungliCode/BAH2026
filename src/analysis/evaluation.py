"""
src/analysis/evaluation.py
==========================
Spatially and topologically faithful graph evaluation against OSM ground truth:
  • Edge-sampled buffer IoU, Precision, Recall, Dice (F1), and relaxed rIoU (cKDTree)
  • APLS (Average Path Length Similarity, SpaceNet standard) using matched O-D pairs
  • Path length MAE / MAPE / RMSE across geographically snapped pairs
"""

from __future__ import annotations

import math
import random
from typing import Any

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree

from src.models.metrics import path_length_error


def _extract_node_latlon(G: nx.Graph, node_id: Any) -> tuple[float, float] | None:
    d = G.nodes.get(node_id, {})
    lat = d.get("y", d.get("lat"))
    lon = d.get("x", d.get("lon"))
    if lat is not None and lon is not None:
        return float(lat), float(lon)
    if "," in str(node_id):
        try:
            parts = str(node_id).split(",")
            if len(parts) >= 2:
                return float(parts[0]), float(parts[1])
        except Exception:
            pass
    return None


def _project_to_meters(
    latlons: np.ndarray, ref_lat: float
) -> np.ndarray:
    """Project (N, 2) [lat, lon] array to local tangent plane meters [x_m, y_m]."""
    if len(latlons) == 0:
        return np.empty((0, 2), dtype=np.float64)
    cos_lat = max(math.cos(math.radians(ref_lat)), 0.1)
    m_lat = 111_320.0
    m_lon = 111_320.0 * cos_lat
    return np.column_stack([latlons[:, 1] * m_lon, latlons[:, 0] * m_lat])


def _sample_edge_points(
    G: nx.Graph,
    ref_lat: float,
    bbox: tuple[float, float, float, float] | None = None,
    step_m: float = 10.0,
) -> np.ndarray:
    """Sample points densely along all edges within `bbox` and return (N, 2) meter coords."""
    pts: list[tuple[float, float]] = []
    cos_lat = max(math.cos(math.radians(ref_lat)), 0.1)
    m_lat = 111_320.0
    m_lon = 111_320.0 * cos_lat

    for u, v, data in G.edges(data=True):
        ll_u = _extract_node_latlon(G, u)
        ll_v = _extract_node_latlon(G, v)
        if ll_u is None or ll_v is None:
            continue
        if bbox is not None:
            w, s, e, n = bbox
            in_u = s <= ll_u[0] <= n and w <= ll_u[1] <= e
            in_v = s <= ll_v[0] <= n and w <= ll_v[1] <= e
            if not (in_u or in_v):
                continue

        x1, y1 = ll_u[1] * m_lon, ll_u[0] * m_lat
        x2, y2 = ll_v[1] * m_lon, ll_v[0] * m_lat
        seg_len = math.hypot(x2 - x1, y2 - y1)
        n_pts = max(int(math.ceil(seg_len / max(step_m, 1.0))) + 1, 2)
        xs = np.linspace(x1, x2, n_pts)
        ys = np.linspace(y1, y2, n_pts)
        pts.extend(zip(xs.tolist(), ys.tolist()))

    return np.array(pts, dtype=np.float64) if pts else np.empty((0, 2), dtype=np.float64)


def _to_length_graph(G: nx.Graph) -> nx.Graph:
    """Build simple undirected graph weighted by physical length in metres."""
    U = nx.Graph()
    for n, d in G.nodes(data=True):
        U.add_node(n, **d)
    for u, v, d in G.edges(data=True):
        if u == v:
            continue
        length = float(d.get("length_m", d.get("length", d.get("weight", 1.0))))
        if length <= 0 or not math.isfinite(length):
            length = 1.0
        if U.has_edge(u, v):
            U[u][v]["length"] = min(U[u][v]["length"], length)
        else:
            U.add_edge(u, v, length=length)
    return U


def evaluate_graph_against_osm(
    model_graph: nx.Graph,
    osm_graph: nx.Graph,
    bbox: tuple[float, float, float, float] | None = None,
    buffer_m: float = 15.0,
    snap_radius_m: float = 50.0,
    apls_samples: int = 25,
    seed: int = 42,
) -> dict[str, Any]:
    """
    Compare `model_graph` against `osm_graph` using true spatial buffer matching
    and geographically snapped APLS (Average Path Length Similarity).
    """
    n_model = model_graph.number_of_nodes()
    n_osm = osm_graph.number_of_nodes()

    if n_model > 0:
        components = list(nx.weakly_connected_components(model_graph)) if model_graph.is_directed() else list(nx.connected_components(model_graph))
        lcc_size = max(len(c) for c in components)
        conn_ratio = lcc_size / n_model
    else:
        conn_ratio = 0.0

    # Determine reference latitude for local tangent-plane projection
    if bbox is not None:
        ref_lat = 0.5 * (bbox[1] + bbox[3])
    else:
        sample_lats = [
            ll[0]
            for n in list(osm_graph.nodes())[:50]
            if (ll := _extract_node_latlon(osm_graph, n)) is not None
        ]
        ref_lat = float(np.mean(sample_lats)) if sample_lats else 12.97

    # ── 1. Spatial Buffer Precision / Recall / Dice / IoU ─────────────────────
    pts_model = _sample_edge_points(model_graph, ref_lat, bbox=bbox)
    pts_osm = _sample_edge_points(osm_graph, ref_lat, bbox=bbox)

    if len(pts_model) > 0 and len(pts_osm) > 0:
        tree_model = cKDTree(pts_model)
        tree_osm = cKDTree(pts_osm)

        d_m2o, _ = tree_osm.query(pts_model, k=1)
        d_o2m, _ = tree_model.query(pts_osm, k=1)

        tp_m = int(np.sum(d_m2o <= buffer_m))
        tp_o = int(np.sum(d_o2m <= buffer_m))
        precision = tp_m / len(pts_model)
        recall = tp_o / len(pts_osm)
        dice = (2.0 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        tp_avg = 0.5 * (tp_m + tp_o)
        denom = len(pts_model) + len(pts_osm) - tp_avg
        iou = tp_avg / denom if denom > 0 else 0.0

        # Relaxed IoU with 1.5x spatial buffer tolerance
        relaxed_buf = buffer_m * 1.5
        tp_rm = int(np.sum(d_m2o <= relaxed_buf))
        tp_ro = int(np.sum(d_o2m <= relaxed_buf))
        tp_ravg = 0.5 * (tp_rm + tp_ro)
        denom_r = len(pts_model) + len(pts_osm) - tp_ravg
        r_iou = tp_ravg / denom_r if denom_r > 0 else 0.0
    else:
        precision = 0.0
        recall = 0.0
        dice = 0.0
        iou = 0.0
        r_iou = 0.0

    # ── 2. Geographically Snapped APLS & Path Length Errors ───────────────────
    U_model = _to_length_graph(model_graph)
    U_osm = _to_length_graph(osm_graph)

    model_nodes_ll = [
        (n, ll) for n in U_model.nodes() if (ll := _extract_node_latlon(U_model, n)) is not None
    ]
    osm_nodes_ll = [
        (n, ll) for n in U_osm.nodes() if (ll := _extract_node_latlon(U_osm, n)) is not None
    ]

    apls_scores: list[float] = []
    pred_lengths: list[float] = []
    osm_lengths: list[float] = []

    if len(model_nodes_ll) >= 2 and len(osm_nodes_ll) >= 2:
        m_ids = [item[0] for item in model_nodes_ll]
        m_pts_m = _project_to_meters(np.array([item[1] for item in model_nodes_ll]), ref_lat)
        o_ids = [item[0] for item in osm_nodes_ll]
        o_pts_m = _project_to_meters(np.array([item[1] for item in osm_nodes_ll]), ref_lat)

        model_node_tree = cKDTree(m_pts_m)
        rng = random.Random(seed)

        attempts = 0
        max_attempts = apls_samples * 4
        while len(apls_scores) < apls_samples and attempts < max_attempts:
            attempts += 1
            idx_a, idx_b = rng.sample(range(len(o_ids)), 2)
            o_src, o_dst = o_ids[idx_a], o_ids[idx_b]
            if float(np.linalg.norm(o_pts_m[idx_a] - o_pts_m[idx_b])) < 30.0:
                continue
            try:
                len_osm = nx.shortest_path_length(U_osm, o_src, o_dst, weight="length")
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue
            if len_osm <= 0:
                continue

            d_src, m_idx_src = model_node_tree.query(o_pts_m[idx_a], k=1)
            d_dst, m_idx_dst = model_node_tree.query(o_pts_m[idx_b], k=1)
            if d_src > snap_radius_m or d_dst > snap_radius_m:
                apls_scores.append(0.0)
                continue

            m_src, m_dst = m_ids[int(m_idx_src)], m_ids[int(m_idx_dst)]
            try:
                len_model = nx.shortest_path_length(U_model, m_src, m_dst, weight="length")
                rel_err = abs(len_model - len_osm) / max(len_osm, 1.0)
                apls_scores.append(max(0.0, 1.0 - min(1.0, rel_err)))
                pred_lengths.append(float(len_model))
                osm_lengths.append(float(len_osm))
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                apls_scores.append(0.0)

    apls = float(np.mean(apls_scores)) if apls_scores else 0.0
    pl_errs = (
        path_length_error(pred_lengths, osm_lengths)
        if pred_lengths
        else {"mae_m": 0.0, "mape_pct": 0.0, "rmse_m": 0.0}
    )

    # Filter model node count by bbox if provided
    if bbox is not None:
        w, s, e, n = bbox
        model_count = sum(
            1
            for _, ll in model_nodes_ll
            if s <= ll[0] <= n and w <= ll[1] <= e
        ) or n_model
    else:
        model_count = n_model

    return {
        "iou": round(iou * 100, 1),
        "dice": round(dice * 100, 1),
        "r_iou": round(r_iou * 100, 1),
        "precision": round(precision * 100, 1),
        "recall": round(recall * 100, 1),
        "apls": round(apls * 100, 1),
        "connectivity_ratio": round(conn_ratio * 100, 1),
        "topological_accuracy": round(apls * 100, 1),
        "model_nodes": model_count,
        "osm_nodes": n_osm,
        "n_apls_pairs": len(apls_scores),
        "path_length_mae_m": round(pl_errs["mae_m"], 2),
        "path_length_mape_pct": round(pl_errs["mape_pct"], 2),
        "path_length_rmse_m": round(pl_errs["rmse_m"], 2),
        "generalisation": (
            "Dense Urban" if n_osm > 500 else ("Suburban" if n_osm > 100 else "Rural")
        ),
    }
