"""
src/graph/weighter.py
======================
Edge weight computation — combines road properties and DEM flood risk.

Final edge weight formula:
    weight = length_m × (1 + FLOOD_MULTIPLIER × flood_risk_score)
               × road_type_factor

This means:
  • A 100m road at sea level (high flood risk) → weight ~400 (4× penalty)
  • A 100m motorway above mean elevation → weight ~100 (standard)

The weighted graph then feeds into shortest-path and betweenness centrality,
ensuring flood-prone roads have lower "attractiveness" for routing.
"""

from __future__ import annotations

import math
from pathlib import Path

import networkx as nx
import numpy as np
import rasterio
from rasterio.sample import sample_gen

from src.config.constants import (
    DEM_FLOOD_ELEVATION_M,
    FLOOD_RISK_WEIGHT_MULTIPLIER,
)
from src.config.paths import PATHS
from src.utils.geo_utils import compute_flood_risk_score
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_weighter")

# Road type priority factor (lower = more preferred)
HIGHWAY_FACTORS: dict[str, float] = {
    "motorway": 0.5,
    "motorway_link": 0.6,
    "trunk": 0.7,
    "trunk_link": 0.75,
    "primary": 0.8,
    "primary_link": 0.85,
    "secondary": 0.9,
    "secondary_link": 0.92,
    "tertiary": 1.0,
    "tertiary_link": 1.05,
    "residential": 1.2,
    "service": 1.5,
    "track": 2.0,
    "path": 3.0,
    "unclassified": 1.1,
}


class EdgeWeighter:
    """
    Computes and applies edge weights to a road network graph.
    Also annotates node attributes with flood_risk_score for the gatekeeper.
    """

    def __init__(self, G: nx.MultiDiGraph) -> None:
        self.G = G
        self._dem_path = PATHS.raw.bhuvan_dem

    def weight_all_edges(self) -> nx.MultiDiGraph:
        """
        Apply weights to all edges. Modifies graph in-place.
        Returns the same graph (for chaining).
        """
        log.info("weighting_edges", n_edges=self.G.number_of_edges())

        dem_file = self._first_dem_file()
        dem_available = dem_file is not None
        if not dem_available:
            log.warning("dem_not_available_using_length_only")

        updated = 0
        dem_ds = rasterio.open(dem_file) if dem_available else None
        try:
            for u, v, key, data in self.G.edges(data=True, keys=True):
                length_m = data.get("length_m", data.get("length", 50.0))
                highway = data.get("highway", "unclassified")
                if isinstance(highway, list):
                    highway = highway[0]   # osmnx sometimes gives a list

                road_factor = HIGHWAY_FACTORS.get(highway, 1.0)

                if dem_ds is not None:
                    node_data = self.G.nodes.get(u, {})
                    lat = node_data.get("y", node_data.get("lat", DEM_FLOOD_ELEVATION_M))
                    lon = node_data.get("x", node_data.get("lon", 0.0))
                    elevation, slope_deg, sink_m = self._sample_terrain(dem_ds, lat, lon)
                    flood_risk = compute_flood_risk_score(
                        elevation,
                        slope_deg=slope_deg,
                        sink_depth_m=sink_m,
                    )
                else:
                    flood_risk = 0.0

                weight = float(length_m) * road_factor * (
                    1.0 + FLOOD_RISK_WEIGHT_MULTIPLIER * flood_risk
                )

                self.G[u][v][key]["weight"] = weight
                self.G[u][v][key]["flood_risk_score"] = flood_risk
                updated += 1
        finally:
            if dem_ds is not None:
                dem_ds.close()

        # Propagate flood risk to nodes (average of adjacent edges)
        self._annotate_node_flood_risk()

        log.info("weighting_complete", n_updated=updated)
        return self.G

    def _annotate_node_flood_risk(self) -> None:
        """Set node-level flood_risk_score as mean of incident edges."""
        for node in self.G.nodes():
            risks = [
                self.G[u][v][k].get("flood_risk_score", 0.0)
                for u, v, k in self.G.edges(node, keys=True)
            ]
            self.G.nodes[node]["flood_risk_score"] = float(np.mean(risks)) if risks else 0.0

    def _first_dem_file(self) -> Path | None:
        dem_files = list(self._dem_path.glob("*.tif"))
        return dem_files[0] if dem_files else None

    def _is_dem_available(self) -> bool:
        return self._first_dem_file() is not None

    def _sample_terrain(
        self, src: rasterio.DatasetReader, lat: float, lon: float
    ) -> tuple[float, float | None, float]:
        """Sample DEM elevation, local slope (deg), and sink depth in a 3x3 window."""
        try:
            row, col = src.index(lon, lat)
            r0, c0 = max(row - 1, 0), max(col - 1, 0)
            r1, c1 = min(row + 2, src.height), min(col + 2, src.width)
            if r0 >= src.height or c0 >= src.width or r1 <= r0 or c1 <= c0:
                return DEM_FLOOD_ELEVATION_M, None, 0.0
            win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
            patch = src.read(1, window=win).astype(np.float64)
            valid = patch[patch > -9999]
            if len(valid) == 0:
                return DEM_FLOOD_ELEVATION_M, None, 0.0
            center = float(patch[min(row - r0, patch.shape[0] - 1), min(col - c0, patch.shape[1] - 1)])
            if center <= -9999:
                center = float(np.mean(valid))
            sink_m = max(float(np.mean(valid)) - center, 0.0)
            if patch.shape[0] >= 2 and patch.shape[1] >= 2:
                res_m = abs(float(src.res[0])) * 111_320.0 if abs(src.res[0]) < 1.0 else abs(float(src.res[0]))
                gy, gx = np.gradient(patch, max(res_m, 1.0))
                slope_rad = math.atan(float(np.hypot(gx.mean(), gy.mean())))
                slope_deg = math.degrees(slope_rad)
            else:
                slope_deg = None
            return center, slope_deg, sink_m
        except Exception:
            return DEM_FLOOD_ELEVATION_M, None, 0.0

    def _sample_elevation(self, lat: float, lon: float) -> float:
        """Sample DEM elevation at a single lat/lon point."""
        dem_file = self._first_dem_file()
        if not dem_file:
            return DEM_FLOOD_ELEVATION_M

        try:
            with rasterio.open(dem_file) as src:
                for val in sample_gen(src, [(lon, lat)]):
                    elev = float(val[0])
                    return elev if elev > -9999 else DEM_FLOOD_ELEVATION_M
        except Exception:
            return DEM_FLOOD_ELEVATION_M

        return DEM_FLOOD_ELEVATION_M
