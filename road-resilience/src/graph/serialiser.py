"""
src/graph/serialiser.py
========================
Save/load the road graph in multiple formats.

Formats supported:
  • GraphML     — lossless, portable, works with Gephi / yEd
  • GeoJSON     — for web rendering and GIS tools
  • Pickle      — fastest load (Python-only, never commit to git)
  • JSON        — node/edge metadata without geometry
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import networkx as nx

from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_serialiser")


class GraphSerialiser:
    """Static utility class for graph I/O in multiple formats."""

    # ── GraphML ───────────────────────────────────────────────────────────────

    @staticmethod
    def save_graphml(G: nx.MultiDiGraph, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        nx.write_graphml(G, str(path))
        log.info("saved_graphml", path=str(path), nodes=G.number_of_nodes())

    @staticmethod
    def load_graphml(path: Path) -> nx.MultiDiGraph:
        G = nx.read_graphml(str(path))
        log.info("loaded_graphml", path=str(path), nodes=G.number_of_nodes())
        return G

    # ── Pickle ────────────────────────────────────────────────────────────────

    @staticmethod
    def save_pickle(G: nx.MultiDiGraph, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(G, f, protocol=pickle.HIGHEST_PROTOCOL)
        log.info("saved_pickle", path=str(path))

    @staticmethod
    def load_pickle(path: Path) -> nx.MultiDiGraph:
        with open(path, "rb") as f:
            G = pickle.load(f)
        log.info("loaded_pickle", path=str(path), nodes=G.number_of_nodes())
        return G

    # ── GeoJSON ───────────────────────────────────────────────────────────────

    @staticmethod
    def save_geojson_edges(G: nx.MultiDiGraph, path: Path) -> None:
        """Export graph edges as GeoJSON LineStrings."""
        path.parent.mkdir(parents=True, exist_ok=True)
        features = []
        for u, v, data in G.edges(data=True):
            u_data = G.nodes.get(u, {})
            v_data = G.nodes.get(v, {})
            feat = {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [u_data.get("x", u_data.get("lon", 0)), u_data.get("y", u_data.get("lat", 0))],
                        [v_data.get("x", v_data.get("lon", 0)), v_data.get("y", v_data.get("lat", 0))],
                    ],
                },
                "properties": {k: v for k, v in data.items() if k != "geometry"},
            }
            features.append(feat)

        fc = {"type": "FeatureCollection", "features": features}
        with open(path, "w") as f:
            json.dump(fc, f)
        log.info("saved_geojson_edges", path=str(path), n_edges=len(features))

    @staticmethod
    def save_geojson_nodes(G: nx.MultiDiGraph, path: Path) -> None:
        """Export graph nodes as GeoJSON Points."""
        path.parent.mkdir(parents=True, exist_ok=True)
        features = []
        for node_id, data in G.nodes(data=True):
            lat = data.get("y", data.get("lat", 0))
            lon = data.get("x", data.get("lon", 0))
            feat = {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {"node_id": node_id, **data},
            }
            features.append(feat)

        fc = {"type": "FeatureCollection", "features": features}
        with open(path, "w") as f:
            json.dump(fc, f)
        log.info("saved_geojson_nodes", path=str(path), n_nodes=len(features))
