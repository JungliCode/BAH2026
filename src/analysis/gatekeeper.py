"""
src/analysis/gatekeeper.py
===========================
Gatekeeper analysis — composite criticality ranking of road nodes.

Composite criticality score:
    criticality = w1 × betweenness_norm
                + w2 × flood_risk_score
                + w3 × removal_impact_norm

where `removal_impact_norm` combines:
  • Tarjan articulation-point disconnection severity (O(V+E))
  • First-order Fiedler spectral edge-cut sensitivity sum_{(u,v) in delta(i)} c_uv (v_2[u]-v_2[v])^2
"""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np

from src.analysis.centrality import CentralityAnalyser
from src.analysis.spectral import (
    build_conductance_graph,
    compute_fiedler_pair,
    largest_connected_subgraph,
)
from src.config.constants import CRITICALITY_TOP_N
from src.utils.logger import get_logger

log = get_logger(__name__, component="gatekeeper")

# Weights for the composite criticality formula
W_BETWEENNESS: float = 0.5
W_FLOOD_RISK: float = 0.3
W_REMOVAL_IMPACT: float = 0.2


@dataclass
class CriticalNode:
    node_id: str
    lat: float
    lon: float
    betweenness: float
    closeness: float
    flood_risk_score: float
    criticality_score: float
    rank: int
    removal_impact: float = 0.0
    is_articulation: bool = False


class GatekeeperAnalyser:
    """
    Ranks road junctions by composite criticality:
      betweenness + flood risk + structural/spectral removal impact.
    """

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G

    def rank(
        self,
        top_n: int = CRITICALITY_TOP_N,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> list[dict]:
        """Return top-N critical nodes as a list of dicts (API-serialisable)."""
        if self.G.number_of_nodes() == 0:
            return []

        log.info("ranking_critical_nodes", top_n=top_n)

        # Get or compute betweenness
        sample_node = next(iter(self.G.nodes(data=True)), (None, {}))
        if "betweenness" not in sample_node[1]:
            log.info("computing_betweenness_for_gatekeeper")
            analyser = CentralityAnalyser(self.G)
            betweenness = analyser.compute("betweenness")
            nx.set_node_attributes(self.G, betweenness, "betweenness")
        else:
            betweenness = nx.get_node_attributes(self.G, "betweenness")

        # Retrieve flood risk scores (set by graph/weighter.py)
        flood_risk = nx.get_node_attributes(self.G, "flood_risk_score")

        # Compute structural & spectral removal impact in O(V+E) + 1 LCC eigensolve
        removal_impact_map, art_points = self._compute_removal_impacts()

        node_ids = list(betweenness.keys())
        b_values = np.array(list(betweenness.values()), dtype=np.float64)
        f_values = np.array([flood_risk.get(n, 0.0) for n in node_ids], dtype=np.float64)
        r_values = np.array([removal_impact_map.get(n, 0.0) for n in node_ids], dtype=np.float64)

        b_norm = b_values / (b_values.max() + 1e-8)
        f_norm = f_values / (f_values.max() + 1e-8)
        r_norm = r_values / (r_values.max() + 1e-8)

        criticality = (
            W_BETWEENNESS * b_norm
            + W_FLOOD_RISK * f_norm
            + W_REMOVAL_IMPACT * r_norm
        )

        ranked_indices = np.argsort(criticality)[::-1]

        results: list[dict] = []
        min_distance_deg = 0.002  # ~200 meters for geo graphs
        is_cartesian = self._looks_cartesian()
        min_dist = 20.0 if is_cartesian else min_distance_deg

        U_undir, _ = build_conductance_graph(self.G)
        lcc = largest_connected_subgraph(U_undir)

        for idx in ranked_indices:
            node_id = node_ids[idx]
            node_data = self.G.nodes.get(node_id, {})
            lat, lon = self._extract_lat_lon(node_id, node_data)

            if bbox:
                w, s, e, n = bbox
                if not (w <= lon <= e and s <= lat <= n):
                    continue

            is_too_close = any(
                ((lat - existing["lat"]) ** 2 + (lon - existing["lon"]) ** 2) ** 0.5 < min_dist
                for existing in results
            )
            if is_too_close:
                continue

            closeness_val = node_data.get("closeness")
            if closeness_val is None:
                closeness_val = (
                    float(nx.closeness_centrality(lcc, u=node_id))
                    if node_id in lcc and lcc.number_of_nodes() > 1
                    else 0.0
                )

            results.append({
                "node_id": node_id,
                "lat": float(lat),
                "lon": float(lon),
                "betweenness": float(b_values[idx]),
                "closeness": float(closeness_val),
                "flood_risk_score": float(f_values[idx]),
                "criticality_score": float(criticality[idx]),
                "removal_impact": float(r_norm[idx]),
                "is_articulation": node_id in art_points,
                "rank": len(results) + 1,
            })
            if len(results) >= top_n:
                break

        log.info(
            "gatekeeper_done",
            n_nodes=len(results),
            top_score=results[0]["criticality_score"] if results else 0,
        )
        return results

    def _compute_removal_impacts(self) -> tuple[dict[str, float], set[str]]:
        """
        Combine Tarjan articulation-point disconnection severity with spectral
        Fiedler-eigenvector gradient energy per node.
        """
        U, _ = build_conductance_graph(self.G)
        n = U.number_of_nodes()
        if n < 2:
            return {node: 0.0 for node in U.nodes()}, set()

        art_points = set(nx.articulation_points(U))

        # Estimate disconnection severity of articulation points from biconnected components
        art_scores: dict[str, float] = {node: 0.0 for node in U.nodes()}
        if art_points:
            for comp in nx.biconnected_components(U):
                comp_size = len(comp)
                for node in comp:
                    if node in art_points:
                        art_scores[node] += comp_size / max(n, 1)

        # First-order Fiedler cut energy: sum_{(u,v) incident to i} c_uv * (v2[u] - v2[v])^2
        lcc = largest_connected_subgraph(U)
        _, v2 = compute_fiedler_pair(lcc, weight_attr="conductance")
        spec_scores: dict[str, float] = {node: 0.0 for node in U.nodes()}
        if v2:
            for u, v, data in lcc.edges(data=True):
                cond = float(data.get("conductance", 1.0))
                diff = v2.get(u, 0.0) - v2.get(v, 0.0)
                energy = cond * (diff * diff)
                spec_scores[u] += energy
                spec_scores[v] += energy

        max_art = max(art_scores.values(), default=0.0) or 1.0
        max_spec = max(spec_scores.values(), default=0.0) or 1.0
        combined = {
            node: 0.5 * (art_scores[node] / max_art) + 0.5 * (spec_scores[node] / max_spec)
            for node in U.nodes()
        }
        return combined, art_points

    def _looks_cartesian(self) -> bool:
        """Heuristic to distinguish pixel-space cartesian graphs from WGS84 lat/lon."""
        for node_id, data in self.G.nodes(data=True):
            lat, lon = self._extract_lat_lon(node_id, data)
            if abs(lat) > 90 or abs(lon) > 180:
                return True
            if lat != 0.0 or lon != 0.0:
                return False
        return False

    @staticmethod
    def _extract_lat_lon(node_id: str, node_data: dict) -> tuple[float, float]:
        lat = float(node_data.get("y", node_data.get("lat", 0.0)))
        lon = float(node_data.get("x", node_data.get("lon", 0.0)))
        if lat == 0.0 and lon == 0.0 and "," in str(node_id):
            try:
                parts = str(node_id).split(",")
                lat = float(parts[0])
                lon = float(parts[1])
            except Exception:
                pass
        return lat, lon
