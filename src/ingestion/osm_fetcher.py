"""
src/ingestion/osm_fetcher.py
=============================
OpenStreetMap road network fetcher using OSMnx.

Exports:
  • GraphML — for NetworkX analysis
  • GeoJSON (nodes + edges) — for mask generation and API serving
  • Binary road mask raster — aligned to Sentinel-2 AOI

Usage:
    rr ingest osm --city bengaluru
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import networkx as nx
import osmnx as ox

from src.config.constants import BENGALURU_PLACE_NAME, OSM_NETWORK_TYPE
from src.config.paths import PATHS
from src.config.settings import settings
from src.utils.logger import get_logger
from src.utils.overpass import configure_osmnx_for_mirror

log = get_logger(__name__, component="osm_fetcher")


class OSMFetcher:
    """
    Fetches OpenStreetMap road network data for a given city/AOI.

    Design decisions:
    - Uses osmnx with `retain_all=False` to keep only the largest connected component.
    - Simplifies geometry so edges are clean straight segments (better for graph analysis).
    - Exports both routable graph (GraphML) and visual layers (GeoJSON).
    - Idempotent: skips download if output already exists.
    """

    def __init__(self, place: str = BENGALURU_PLACE_NAME) -> None:
        self.place = place
        self.out_dir = PATHS.raw.osm
        self.out_dir.mkdir(parents=True, exist_ok=True)

        # Configure osmnx behaviour
        if settings.overpass_urls:
            configure_osmnx_for_mirror(settings.overpass_urls[0])
        ox.settings.log_console = False
        ox.settings.use_cache = True
        ox.settings.cache_folder = str(self.out_dir / ".oxcache")

    # ── Download ──────────────────────────────────────────────────────────────

    def fetch(self) -> nx.MultiDiGraph:
        """
        Download or load cached road network for the configured city.
        Returns a NetworkX MultiDiGraph with geometry and OSM attributes.
        """
        graphml_path = self._graphml_path()

        if graphml_path.exists():
            log.info("loading_cached_graph", path=str(graphml_path))
            return ox.load_graphml(graphml_path)

        log.info("fetching_osm_network", place=self.place, network_type=OSM_NETWORK_TYPE)
        G = ox.graph_from_place(
            self.place,
            network_type=OSM_NETWORK_TYPE,
            simplify=True,
            retain_all=False,
        )

        # Add useful computed edge attributes
        G = ox.add_edge_speeds(G)          # speed_kph from highway tag
        G = ox.add_edge_travel_times(G)    # travel_time from speed + length

        log.info(
            "osm_graph_fetched",
            nodes=G.number_of_nodes(),
            edges=G.number_of_edges(),
        )

        self._save_all(G)
        return G

    # ── Export ────────────────────────────────────────────────────────────────

    def _save_all(self, G: nx.MultiDiGraph) -> None:
        """Save GraphML, edge GeoJSON, and node GeoJSON."""
        self._save_graphml(G)
        self._save_geojson(G)

    def _save_graphml(self, G: nx.MultiDiGraph) -> None:
        path = self._graphml_path()
        ox.save_graphml(G, filepath=path)
        log.info("saved_graphml", path=str(path))

    def _save_geojson(self, G: nx.MultiDiGraph) -> None:
        nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)

        edges_path = self.out_dir / "bengaluru_roads.geojson"
        nodes_path = self.out_dir / "bengaluru_nodes.geojson"

        edges_gdf.reset_index().to_file(str(edges_path), driver="GeoJSON")
        nodes_gdf.reset_index().to_file(str(nodes_path), driver="GeoJSON")

        log.info(
            "saved_geojson",
            edges_path=str(edges_path),
            nodes_path=str(nodes_path),
            n_edges=len(edges_gdf),
            n_nodes=len(nodes_gdf),
        )

    def _graphml_path(self) -> Path:
        safe_name = self.place.lower().replace(",", "").replace(" ", "_")
        return self.out_dir / f"{safe_name}_{OSM_NETWORK_TYPE}.graphml"

    # ── Validation Helpers ────────────────────────────────────────────────────

    def get_stats(self, G: nx.MultiDiGraph) -> dict:
        """Return basic stats dict — used by validator.py for benchmarking."""
        return {
            "n_nodes": G.number_of_nodes(),
            "n_edges": G.number_of_edges(),
            "n_components": nx.number_weakly_connected_components(G),
            "average_degree": sum(d for _, d in G.degree()) / G.number_of_nodes(),
            "is_strongly_connected": nx.is_strongly_connected(G),
        }


# ── Convenience wrapper ───────────────────────────────────────────────────────

def fetch_bengaluru_osm() -> nx.MultiDiGraph:
    """Called by pipeline/stage_01_ingest.py."""
    fetcher = OSMFetcher(BENGALURU_PLACE_NAME)
    return fetcher.fetch()
