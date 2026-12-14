"""
src/services/graph_service.py
==============================
GraphService — the central in-memory graph singleton.

Loads the road graph once at API startup and serves all requests from memory.
All read operations are thread-safe (NetworkX graphs are read-safe from multiple threads).
Write operations (graph reload) use a lock.

Responsibilities:
  • Load/unload the NetworkX graph from disk
  • Cache analysis results (centrality, resilience report) with TTL
  • Provide GeoJSON serialisation for API responses
  • Expose gatekeeper node ranking
"""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Optional

import networkx as nx

from src.analysis.centrality import CentralityAnalyser
from src.analysis.resilience import ResilienceAnalyser, ResilienceReport
from src.analysis.gatekeeper import GatekeeperAnalyser
from src.config.paths import PATHS
from src.config.settings import settings
from src.graph.serialiser import GraphSerialiser
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_service")

_CACHE_TTL = settings.cache_ttl_seconds


class GraphService:
    """
    Application-level service for the road graph.
    Instantiated once at startup, accessed via FastAPI's app.state.
    """

    def __init__(self) -> None:
        self._graph: Optional[nx.MultiDiGraph] = None
        self._resilience_cache: Optional[tuple[float, ResilienceReport]] = None
        self._centrality_cache: dict[str, tuple[float, dict]] = {}
        self._lock = asyncio.Lock()

    @property
    def is_loaded(self) -> bool:
        return self._graph is not None

    @property
    def graph(self) -> nx.MultiDiGraph:
        if self._graph is None:
            raise RuntimeError("Graph not loaded. Call await load() first.")
        return self._graph

    @graph.setter
    def graph(self, G: nx.MultiDiGraph) -> None:
        self._graph = G
        self._resilience_cache = None
        self._centrality_cache = {}

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def load(self) -> None:
        """Load the road graph from disk. Called at API startup."""
        async with self._lock:
            graphml_path = PATHS.outputs.bengaluru_road_graph
            osm_path = PATHS.raw.osm / "bengaluru_karnataka_india_drive.graphml"

            # Prefer final weighted graph, fall back to OSM graph, then empty
            if graphml_path.exists():
                log.info("loading_final_graph", path=str(graphml_path))
                self._graph = GraphSerialiser.load_graphml(graphml_path)
            elif osm_path.exists():
                log.warning("final_graph_not_found_using_osm", path=str(osm_path))
                self._graph = GraphSerialiser.load_graphml(osm_path)
            else:
                log.warning("no_graph_found_creating_empty")
                self._graph = nx.MultiDiGraph()

            log.info(
                "graph_loaded",
                n_nodes=self._graph.number_of_nodes(),
                n_edges=self._graph.number_of_edges(),
            )

    def unload(self) -> None:
        self._graph = None
        self._resilience_cache = None
        self._centrality_cache.clear()
        log.info("graph_unloaded")

    # ── Stats ─────────────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        G = self.graph
        n = G.number_of_nodes()
        e = G.number_of_edges()
        total_length = sum(
            d.get("length_m", 0) for _, _, d in G.edges(data=True)
        ) / 1000.0  # km

        return {
            "n_nodes": n,
            "n_edges": e,
            "n_components": nx.number_weakly_connected_components(G),
            "is_connected": n > 0 and nx.is_weakly_connected(G),
            "avg_degree": sum(d for _, d in G.degree()) / n if n > 0 else 0,
            "total_length_km": round(total_length, 2),
        }

    # ── GeoJSON ───────────────────────────────────────────────────────────────

    def get_geojson(
        self,
        bbox: tuple | None = None,
        limit: int = 5000,
    ) -> dict:
        """Serialise road edges as GeoJSON FeatureCollection."""
        features = []
        for u, v, data in self.graph.edges(data=True):
            u_data = self.graph.nodes[u]
            v_data = self.graph.nodes[v]

            # Bbox filter
            if bbox:
                w, s, e, n = bbox
                if not (w <= u_data.get("x", 0) <= e and s <= u_data.get("y", 0) <= n):
                    continue

            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [u_data.get("x", 0), u_data.get("y", 0)],
                        [v_data.get("x", 0), v_data.get("y", 0)],
                    ],
                },
                "properties": {
                    "u": u,
                    "v": v,
                    "length_m": data.get("length_m", 0),
                    "highway": data.get("highway", "unclassified"),
                    "flood_risk_score": data.get("flood_risk_score", 0),
                    "weight": data.get("weight", 0),
                },
            })
            if len(features) >= limit:
                break

        return {"type": "FeatureCollection", "features": features}

    def get_criticality_geojson(self, top_n: int = 50) -> dict:
        """Serialise top-N nodes with betweenness scores as GeoJSON."""
        nodes = self.get_critical_nodes(top_n=top_n)
        features = [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [n["lon"], n["lat"]]},
                "properties": n,
            }
            for n in nodes
        ]
        return {"type": "FeatureCollection", "features": features}

    # ── Analysis — cached ──────────────────────────────────────────────────────

    def get_resilience_report(self) -> ResilienceReport:
        now = time.time()
        if self._resilience_cache and (now - self._resilience_cache[0]) < _CACHE_TTL:
            return self._resilience_cache[1]
        report = ResilienceAnalyser(self.graph).compute()
        self._resilience_cache = (now, report)
        return report

    def get_centrality_scores(self, metric: str = "betweenness") -> dict[str, float]:
        now = time.time()
        cached = self._centrality_cache.get(metric)
        if cached and (now - cached[0]) < _CACHE_TTL:
            return cached[1]
        scores = CentralityAnalyser(self.graph).compute(metric=metric)
        self._centrality_cache[metric] = (now, scores)
        return scores

    def get_centrality_geojson(self, metric: str, top_n: int = 100) -> dict:
        scores = self.get_centrality_scores(metric)
        top = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
        features = []
        for node_id, score in top:
            data = self.graph.nodes.get(node_id, {})
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [data.get("x", 0), data.get("y", 0)]},
                "properties": {"node_id": node_id, metric: score},
            })
        return {"type": "FeatureCollection", "features": features}

    def get_critical_nodes(self, top_n: int = 50, bbox: tuple | None = None) -> list[dict]:
        return GatekeeperAnalyser(self.graph).rank(top_n=top_n, bbox=bbox)

    def get_node_detail(self, node_id: str) -> Optional[dict]:
        if node_id not in self.graph:
            return None
        data = self.graph.nodes[node_id]
        neighbours = list(self.graph.neighbors(node_id))
        return {
            "node_id": node_id,
            "lat": data.get("y", data.get("lat", 0)),
            "lon": data.get("x", data.get("lon", 0)),
            "degree": self.graph.degree(node_id),
            "neighbours": neighbours[:20],
            "betweenness": data.get("betweenness"),
            "flood_risk_score": data.get("flood_risk_score"),
        }

    def get_nearest_node(self, lat: float, lon: float) -> Optional[str]:
        if not self.graph or self.graph.number_of_nodes() == 0:
            return None
        # Simple Euclidean distance for local bounding boxes
        closest_node = min(
            self.graph.nodes,
            key=lambda n: (self.graph.nodes[n].get("y", self.graph.nodes[n].get("lat", 0)) - lat)**2 + 
                          (self.graph.nodes[n].get("x", self.graph.nodes[n].get("lon", 0)) - lon)**2
        )
        return closest_node

    def get_shortest_path(
        self, origin: str, destination: str, weight: str = "weight", avoid_node: str | None = None
    ) -> Optional[dict]:
        try:
            G = self.graph
            if avoid_node and avoid_node in G:
                G = G.copy()
                G.remove_node(avoid_node)
            path = nx.shortest_path(G, origin, destination, weight=weight)
            length = nx.shortest_path_length(G, origin, destination, weight=weight)
            coords = self._path_to_coords(G, path)
            return {
                "origin": origin, "destination": destination,
                "nodes": path, "path_coords": coords,
                "total_length_m": length, "n_hops": len(path) - 1,
            }
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    def get_alternative_paths(
        self,
        origin: str,
        destination: str,
        k: int = 3,
        weight: str = "weight",
        avoid_node: str | None = None,
        risk_penalty: float = 2.0,
    ) -> list[dict]:
        """
        Compute up to `k` alternative resilient routes using Yen's k-shortest
        simple paths over a flood-risk-penalised undirected simple graph.
        """
        G = self.graph
        if origin not in G or destination not in G:
            return []

        U = nx.Graph()
        for n, d in G.nodes(data=True):
            if avoid_node and n == avoid_node:
                continue
            U.add_node(n, **d)

        for u, v, data in G.edges(data=True):
            if u == v or (avoid_node and (u == avoid_node or v == avoid_node)):
                continue
            base_w = float(data.get(weight, data.get("length_m", 1.0)))
            flood_r = float(data.get("flood_risk_score", 0.0))
            eff_w = max(base_w, 1e-3) * (1.0 + risk_penalty * max(flood_r, 0.0))
            if U.has_edge(u, v):
                if eff_w < U[u][v]["eff_weight"]:
                    U[u][v]["eff_weight"] = eff_w
                    U[u][v]["flood_risk_score"] = flood_r
            else:
                U.add_edge(u, v, eff_weight=eff_w, flood_risk_score=flood_r)

        if origin not in U or destination not in U:
            return []

        bridges = set(tuple(sorted(e)) for e in nx.bridges(U))
        routes: list[dict] = []
        try:
            gen = nx.shortest_simple_paths(U, origin, destination, weight="eff_weight")
            for idx, path in enumerate(gen, start=1):
                if idx > k:
                    break
                total_len = sum(U[path[i]][path[i + 1]]["eff_weight"] for i in range(len(path) - 1))
                risks = [U[path[i]][path[i + 1]]["flood_risk_score"] for i in range(len(path) - 1)]
                uses_bridge = any(
                    tuple(sorted((path[i], path[i + 1]))) in bridges
                    for i in range(len(path) - 1)
                )
                routes.append({
                    "rank": idx,
                    "origin": origin,
                    "destination": destination,
                    "nodes": path,
                    "path_coords": self._path_to_coords(G, path),
                    "total_length_m": round(float(total_len), 2),
                    "n_hops": len(path) - 1,
                    "avg_flood_risk": round(float(sum(risks) / len(risks)) if risks else 0.0, 4),
                    "max_flood_risk": round(float(max(risks)) if risks else 0.0, 4),
                    "uses_bridge": uses_bridge,
                })
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return []
        return routes

    @staticmethod
    def _path_to_coords(G: nx.MultiDiGraph, path: list[str]) -> list[list[float]]:
        coords: list[list[float]] = []
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            edge_data = G.get_edge_data(u, v)
            if edge_data:
                edge_attrs = list(edge_data.values())[0]
                geom_wkt = edge_attrs.get("geometry", "")
                if isinstance(geom_wkt, str) and geom_wkt.startswith("LINESTRING"):
                    inner = geom_wkt[len("LINESTRING ("):-1]
                    segment_coords = []
                    for pair in inner.split(","):
                        parts = pair.strip().split()
                        if len(parts) >= 2:
                            segment_coords.append([float(parts[1]), float(parts[0])])
                    if segment_coords:
                        u_node = G.nodes[u]
                        u_lat = u_node.get("y", u_node.get("lat", 0))
                        u_lon = u_node.get("x", u_node.get("lon", 0))
                        dist_to_start = (segment_coords[0][0] - u_lat) ** 2 + (segment_coords[0][1] - u_lon) ** 2
                        dist_to_end = (segment_coords[-1][0] - u_lat) ** 2 + (segment_coords[-1][1] - u_lon) ** 2
                        if dist_to_end < dist_to_start:
                            segment_coords.reverse()
                        coords.extend(segment_coords)
                        continue
            d = G.nodes[path[i]]
            coords.append([d.get("y", d.get("lat", 0)), d.get("x", d.get("lon", 0))])
        if path:
            d = G.nodes[path[-1]]
            coords.append([d.get("y", d.get("lat", 0)), d.get("x", d.get("lon", 0))])
        return coords
