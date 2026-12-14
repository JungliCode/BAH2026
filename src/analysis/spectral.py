"""
src/analysis/spectral.py
========================
Shared sparse spectral graph utilities (conductance-weighted Laplacian,
Fiedler eigenvalue/eigenvector, and Largest Connected Component extraction).
"""

from __future__ import annotations

from typing import Any

import networkx as nx
import numpy as np
from scipy.linalg import eigh
from scipy.sparse.linalg import eigsh


def largest_connected_subgraph(G_undirected: nx.Graph) -> nx.Graph:
    """Return the induced subgraph of the Largest Connected Component."""
    if G_undirected.number_of_nodes() == 0:
        return G_undirected
    if nx.is_connected(G_undirected):
        return G_undirected
    largest_nodes = max(nx.connected_components(G_undirected), key=len)
    return G_undirected.subgraph(largest_nodes).copy()


def build_conductance_graph(G: nx.Graph) -> tuple[nx.Graph, float]:
    """
    Collapse a MultiDiGraph/Graph into an undirected simple Graph where every
    edge carries normalized conductance:
        conductance = median_weight / max(weight, 1e-3)
    Higher road impedance (e.g. flood risk or long detours) lowers conductance.
    Returns (undirected_conductance_graph, median_weight).
    """
    raw_weights = [
        float(d.get("weight", d.get("length_m", 1.0)))
        for _, _, d in G.edges(data=True)
        if isinstance(d.get("weight", d.get("length_m", 1.0)), (int, float))
        and float(d.get("weight", d.get("length_m", 1.0))) > 0
    ]
    median_w = float(np.median(raw_weights)) if raw_weights else 1.0
    if median_w <= 0:
        median_w = 1.0

    U = nx.Graph()
    for n, data in G.nodes(data=True):
        U.add_node(n, **data)

    for u, v, data in G.edges(data=True):
        if u == v:
            continue
        w = float(data.get("weight", data.get("length_m", median_w)))
        if w <= 0 or not np.isfinite(w):
            w = median_w
        cond = median_w / max(w, 1e-3)
        if U.has_edge(u, v):
            # Parallel roads add conductance and keep minimum impedance weight
            U[u][v]["conductance"] += cond
            U[u][v]["weight"] = min(U[u][v]["weight"], w)
        else:
            U.add_edge(u, v, weight=w, conductance=cond)

    return U, median_w


def compute_fiedler_pair(
    G_undirected: nx.Graph,
    weight_attr: str | None = "conductance",
) -> tuple[float, dict[Any, float]]:
    """
    Compute the algebraic connectivity (lambda_2) and Fiedler eigenvector v_2
    of a connected undirected graph.

    Uses exact dense eigendecomposition for small graphs (n <= 64) and sparse
    ARPACK eigsh for larger graphs, avoiding ARPACK failures on small/trivial graphs.
    Returns (0.0, {}) if graph has < 2 nodes or is disconnected.
    """
    nodes = list(G_undirected.nodes())
    n = len(nodes)
    if n < 2 or not nx.is_connected(G_undirected):
        return 0.0, {}

    try:
        laplacian_weight = weight_attr if weight_attr else None
        L = nx.laplacian_matrix(G_undirected, nodelist=nodes, weight=laplacian_weight).astype(float)

        if n <= 64:
            vals, vecs = eigh(L.toarray())
            idx = np.argsort(vals)
            fiedler_val = float(max(vals[idx[1]], 0.0))
            vec = vecs[:, idx[1]]
        else:
            # Shift-invert around small negative sigma keeps (L - sigma*I) strictly SPD
            # and converges ~500-1000x faster than unshifted ARPACK which="SM".
            diag = L.diagonal()
            pos_diag = diag[diag > 0]
            scale = float(np.median(pos_diag)) if pos_diag.size > 0 else 1.0
            sigma = -max(1e-6, min(1e-5, 1e-5 * scale))
            try:
                vals, vecs = eigsh(L, k=2, sigma=sigma, which="LM", tol=1e-4)
            except Exception:
                vals, vecs = eigsh(L, k=2, which="SM", tol=1e-4)
            idx = np.argsort(vals)
            fiedler_val = float(max(vals[idx[1]], 0.0))
            vec = vecs[:, idx[1]]

        # Canonical sign orientation for deterministic downstream comparison
        max_abs_idx = int(np.argmax(np.abs(vec)))
        if vec[max_abs_idx] < 0:
            vec = -vec

        fiedler_vec = {node: float(vec[i]) for i, node in enumerate(nodes)}
        return fiedler_val, fiedler_vec
    except Exception:
        return 0.0, {}
