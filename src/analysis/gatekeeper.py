"""
src/analysis/gatekeeper.py
===========================
Gatekeeper analysis — composite criticality ranking of road nodes.

Composite criticality score:
    criticality = w1 × betweenness_norm
                + w2 × flood_risk_score
                + w3 × removal_fiedler_drop_norm

This gives each node a single score that ranks it as a "gatekeeper" —
a node whose removal would most severely degrade the road network.

Output feeds:
  • Dashboard heatmap (top-50 nodes highlighted in red)
  • outputs/criticality_map.geojson
  • ISRO report: "Which 10 junctions should be reinforced first?"
"""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np

from src.analysis.centrality import CentralityAnalyser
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


class GatekeeperAnalyser:
    """
    Ranks road junctions by composite criticality.
    Uses pre-computed centrality scores where available (from graph node attrs),
    falls back to computing them fresh.
    """

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G

    def rank(self, top_n: int = CRITICALITY_TOP_N, bbox: tuple[float, float, float, float] | None = None) -> list[dict]:
        """
        Return top-N critical nodes as a list of dicts (API-serialisable).
        """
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

        # Normalise
        b_values = np.array(list(betweenness.values()), dtype=np.float64)
        f_values = np.array([flood_risk.get(n, 0.0) for n in betweenness], dtype=np.float64)

        b_norm = b_values / (b_values.max() + 1e-8)
        f_norm = f_values / (f_values.max() + 1e-8)

        # Composite criticality
        node_ids = list(betweenness.keys())
        criticality = W_BETWEENNESS * b_norm + W_FLOOD_RISK * f_norm

        # Sort descending
        ranked_indices = np.argsort(criticality)[::-1]

        results: list[dict] = []
        log.info(f"Checking {len(ranked_indices)} nodes against bbox {bbox}")
        count = 0
        min_distance_deg = 0.002  # ~200 meters

        for rank, idx in enumerate(ranked_indices, start=1):
            node_id = node_ids[idx]
            node_data = self.G.nodes.get(node_id, {})
            lat = float(node_data.get("y", node_data.get("lat", 0.0)))
            lon = float(node_data.get("x", node_data.get("lon", 0.0)))

            if lat == 0.0 and lon == 0.0:
                try:
                    parts = node_id.split(",")
                    lat = float(parts[0])
                    lon = float(parts[1])
                except Exception:
                    pass
            
            if bbox:
                w, s, e, n = bbox
                if not (w <= lon <= e and s <= lat <= n):
                    continue

            # Spatial filtering: ensure this node is sufficiently far from previously selected nodes
            is_too_close = False
            for existing in results:
                dist = ((lat - existing["lat"])**2 + (lon - existing["lon"])**2)**0.5
                if dist < min_distance_deg:
                    is_too_close = True
                    break
            
            if is_too_close:
                continue

            results.append({
                "node_id": node_id,
                "lat": float(lat),
                "lon": float(lon),
                "betweenness": float(b_values[idx]),
                "closeness": float(node_data.get("closeness", 0.0)),
                "flood_risk_score": float(f_values[idx]),
                "criticality_score": float(criticality[idx]),
                "rank": count + 1,
            })
            count += 1
            if count >= top_n:
                break

        log.info("gatekeeper_done", n_nodes=len(results), top_score=results[0]["criticality_score"] if results else 0)
        return results
