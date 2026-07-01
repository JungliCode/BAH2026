"""
src/graph/builder.py
=====================
Converts vectorised road GeoJSON (post-skeletonisation) into a weighted
NetworkX MultiDiGraph ready for resilience analysis.

Pipeline position: output of postprocessing/vectoriser.py → input of weighter.py

Key design decisions:
  • Each GeoJSON LineString becomes a directed edge pair (bidirectional by default)
  • Junction nodes are detected automatically by line endpoint proximity
  • Snaps nearby endpoints (< SNAP_TOLERANCE_M) to avoid spurious disconnections
  • Stores per-edge attributes: length_m, highway_type, osm_id, flood_risk_score
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
from shapely.geometry import LineString, MultiLineString, Point, shape

from src.config.constants import DEFAULT_ROAD_WIDTH_M, GRAPH_CRS
from src.config.paths import PATHS
from src.utils.geo_utils import geodesic_length_m
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_builder")

SNAP_TOLERANCE_M: float = 2.0   # metres — snap endpoints within this distance


class RoadGraphBuilder:
    """
    Builds a NetworkX MultiDiGraph from a GeoJSON FeatureCollection of road LineStrings.

    Node ID convention: "{lat:.6f},{lon:.6f}" — round-trip deterministic
    Edge attributes stored: length_m, highway, width_m, osm_id, geometry, flood_risk_score
    """

    def __init__(self, snap_tolerance_m: float = SNAP_TOLERANCE_M, is_cartesian: bool = False) -> None:
        self.snap_tolerance_m = snap_tolerance_m
        self.is_cartesian = is_cartesian
        self._node_registry: dict[str, tuple[float, float]] = {}   # node_id → (lat, lon) or (y, x)

    # ── Public API ────────────────────────────────────────────────────────────

    def build_from_geojson(self, geojson_path: Path) -> nx.MultiDiGraph[Any]:
        """
        Load a GeoJSON file and construct a weighted directed road graph.
        Returns the complete NetworkX graph.
        """
        log.info("building_graph_from_geojson", path=str(geojson_path))

        with open(geojson_path) as f:
            fc = json.load(f)

        features = fc.get("features", [])
        return self.build_from_features(features, source_name=str(geojson_path))

    def build_from_features(self, features: list[dict], source_name: str = "in_memory") -> nx.MultiDiGraph[Any]:
        """
        Construct a weighted directed road graph directly from in-memory GeoJSON features.
        Returns the complete NetworkX graph.
        """
        G = nx.MultiDiGraph(crs=GRAPH_CRS, source=source_name)

        edges_added = 0
        for feat in features:
            geom = shape(feat["geometry"])
            props = feat.get("properties", {})

            if isinstance(geom, LineString):
                self._add_linestring_edge(G, geom, props)
                edges_added += 1
            elif isinstance(geom, MultiLineString):
                for part in geom.geoms:
                    if isinstance(part, LineString):
                        self._add_linestring_edge(G, part, props)
                        edges_added += 1

        log.info(
            "graph_built",
            n_nodes=G.number_of_nodes(),
            n_edges=G.number_of_edges(),
            n_components=nx.number_weakly_connected_components(G),
        )
        return G

    def build_from_osm_graphml(self, graphml_path: Path) -> nx.MultiDiGraph[Any]:
        """
        Load an OSMnx-exported GraphML as the validation ground-truth graph.
        Normalises attribute names to match our schema.
        """
        import osmnx as ox
        G = ox.load_graphml(graphml_path)
        log.info(
            "osm_graph_loaded",
            n_nodes=G.number_of_nodes(),
            n_edges=G.number_of_edges(),
        )
        return G

    # ── Internals ─────────────────────────────────────────────────────────────

    def _add_linestring_edge(
        self,
        G: nx.MultiDiGraph[Any],
        line: LineString,
        props: dict,
    ) -> None:
        """Add a directed bidirectional edge for every segment in a LineString."""
        coords = list(line.coords)   # [(lon, lat), ...]
        if len(coords) < 2:
            return

        raw_width = props.get("width")
        width_m = float(raw_width) if raw_width is not None else float(DEFAULT_ROAD_WIDTH_M)
        highway = props.get("highway", "unclassified")
        osm_id = props.get("osm_id", None)
        oneway = props.get("oneway", False)

        for i in range(len(coords) - 1):
            start_lon, start_lat = coords[i][0], coords[i][1]
            end_lon, end_lat = coords[i+1][0], coords[i+1][1]

            u = self._get_or_create_node(G, start_lat, start_lon)
            v = self._get_or_create_node(G, end_lat, end_lon)

            if self.is_cartesian:
                length_m = ((start_lon - end_lon) ** 2 + (start_lat - end_lat) ** 2) ** 0.5
            else:
                length_m = geodesic_length_m(start_lat, start_lon, end_lat, end_lon)

            # Skip zero-length or snapped duplicate edges
            if u == v or length_m == 0:
                continue

            # Retrieve exact snapped coordinates to prevent visual gaps
            u_lat, u_lon = self._node_registry[u]
            v_lat, v_lon = self._node_registry[v]

            edge_attrs = {
                "length_m": length_m,
                "width_m": width_m,
                "highway": highway,
                "osm_id": osm_id if osm_id is not None else "",
                "flood_risk_score": 0.0,
                "weight": length_m,
                "geometry": LineString([(u_lon, u_lat), (v_lon, v_lat)]).wkt,
            }

            G.add_edge(u, v, **edge_attrs)
            if not oneway:
                G.add_edge(v, u, **edge_attrs)

    def _get_or_create_node(
        self, G: nx.MultiDiGraph, lat: float, lon: float
    ) -> str:
        """
        Return an existing node ID if a nearby node exists (within snap tolerance),
        otherwise create a new node and return its ID.
        """
        node_id = f"{lat:.6f},{lon:.6f}"

        # Check if any existing node is within snap tolerance
        lat_tol = self.snap_tolerance_m / 111000.0
        lon_tol = self.snap_tolerance_m / 110000.0  # approximate, safe for coarse filtering

        for existing_id, (elat, elon) in self._node_registry.items():
            # Fast coarse filter to avoid expensive haversine calls
            if abs(lat - elat) > lat_tol or abs(lon - elon) > lon_tol:
                continue

            if self.is_cartesian:
                dist = ((lat - elat) ** 2 + (lon - elon) ** 2) ** 0.5
            else:
                dist = geodesic_length_m(lat, lon, elat, elon)
                
            if dist < self.snap_tolerance_m:
                return existing_id   # snap to this node

        # Create new node
        self._node_registry[node_id] = (lat, lon)
        G.add_node(node_id, lat=lat, lon=lon, y=lat, x=lon)
        return node_id


# ── Convenience function ──────────────────────────────────────────────────────

def build_bengaluru_graph() -> nx.MultiDiGraph:
    """Build road graph from the vectorised output. Called by stage_06_graph.py."""
    vectorised_path = PATHS.outputs.geojson_dir / "roads_vectorised.geojson"
    if not vectorised_path.exists():
        raise FileNotFoundError(
            f"Vectorised GeoJSON not found at {vectorised_path}. "
            "Run stage_05_postprocess.py first."
        )
    builder = RoadGraphBuilder()
    return builder.build_from_geojson(vectorised_path)
