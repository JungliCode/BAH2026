"""
src/services/postprocessing.py
==============================
Research-grade mask-to-vector-graph postprocessing:
  1. Hysteresis thresholding when soft probability maps are available
  2. Morphological closing + small-component filtering + skeletonization
  3. Collinear degree-1 endpoint gap linking via cKDTree + tangent alignment
  4. Degree-2 chain contraction + Ramer-Douglas-Peucker simplification so graph
     nodes sit at genuine intersections/endpoints while edges carry road shape
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import networkx as nx
import numpy as np
from scipy.spatial import cKDTree
from skimage import filters, measure, morphology

from src.services.base import BaseService
from src.utils.logger import get_logger

log = get_logger(__name__, component="postprocessing_service")


class PostprocessingService(BaseService):
    def initialize(self) -> None:
        log.info("PostprocessingService initialized")

    def run(self, mask: np.ndarray, metadata: Optional[Dict[str, Any]] = None) -> Any:
        """
        Convert binary mask (and optional soft `prob_map` in metadata) into
        simplified geospatial/cartesian LineString road features.
        """
        prob_map = metadata.get("prob_map") if metadata else None
        if prob_map is not None and prob_map.shape == mask.shape:
            # Recover shadowed/faint road segments connected to confident (>= 0.5) predictions
            mask_bool = filters.apply_hysteresis_threshold(prob_map, 0.28, 0.50)
        else:
            mask_bool = mask.astype(bool)

        closed = morphology.closing(mask_bool, morphology.disk(1))
        try:
            cleaned = morphology.remove_small_objects(closed, max_size=39)
        except TypeError:
            cleaned = morphology.remove_small_objects(closed, min_size=40)
        skeleton = morphology.skeletonize(cleaned)

        h, w = skeleton.shape
        bbox = (
            metadata.get("bbox")
            if metadata and "bbox" in metadata
            else (0.0, 0.0, float(w), float(h))
        )

        linestrings = self._trace_skeleton(skeleton, bbox, prob_map=prob_map)

        features = [
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": line,
                },
                "properties": {
                    "source": "segformer_orchestrator",
                    "highway": "unclassified",
                    "width": 5.0,
                },
            }
            for line in linestrings
        ]

        log.info(f"Postprocessing extracted {len(features)} simplified road segments")

        from src.pipeline.models import PostprocessingResult

        return PostprocessingResult(
            features=features,
            cleaned_mask=cleaned.astype(np.uint8),
            skeleton=skeleton.astype(np.uint8),
        )

    def _trace_skeleton(
        self,
        skeleton: np.ndarray,
        bbox: tuple[float, float, float, float],
        prob_map: np.ndarray | None = None,
        max_gap_px: float = 18.0,
        rdp_tolerance_px: float = 1.5,
    ) -> List[List[List[float]]]:
        """
        Build pixel skeleton graph, bridge collinear broken gaps, contract degree-2
        chains into Ramer-Douglas-Peucker simplified polylines, and project to bbox.
        """
        h, w = skeleton.shape
        y, x = np.nonzero(skeleton)
        pixel_set = set(zip(x.tolist(), y.tolist()))

        if not pixel_set:
            return []

        G = nx.Graph()
        for px, py in pixel_set:
            G.add_node((px, py))
            for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                nx_, ny_ = px + dx, py + dy
                if (nx_, ny_) in pixel_set:
                    G.add_edge((px, py), (nx_, ny_))

        # 1. Orientation-aware gap linking between collinear degree-1 dead-ends
        self._link_collinear_gaps(G, prob_map=prob_map, max_gap_px=max_gap_px)

        # 2. Contract degree-2 chains between junctions / endpoints
        junctions = {n for n, d in G.degree() if d != 2}
        for comp in nx.connected_components(G):
            if all(G.degree(n) == 2 for n in comp):
                comp_list = sorted(comp)
                junctions.add(comp_list[0])
                if len(comp_list) > 2:
                    junctions.add(comp_list[len(comp_list) // 2])

        visited_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        lines: List[List[List[float]]] = []

        def px_to_lonlat(px: float, py: float) -> List[float]:
            lon = bbox[0] + (px / max(w, 1)) * (bbox[2] - bbox[0])
            lat = bbox[3] - (py / max(h, 1)) * (bbox[3] - bbox[1])
            return [float(lon), float(lat)]

        for j in junctions:
            for nbr in list(G.neighbors(j)):
                edge = tuple(sorted((j, nbr)))
                if edge in visited_edges:
                    continue

                path = [j, nbr]
                visited_edges.add(edge)

                curr = nbr
                prev = j
                while G.degree(curr) == 2 and curr not in junctions:
                    next_nodes = [n for n in G.neighbors(curr) if n != prev]
                    if not next_nodes:
                        break
                    nxt = next_nodes[0]
                    next_edge = tuple(sorted((curr, nxt)))
                    if next_edge in visited_edges:
                        break
                    visited_edges.add(next_edge)
                    path.append(nxt)
                    prev = curr
                    curr = nxt

                if len(path) < 2:
                    continue

                # Simplify intermediate pixels via Ramer-Douglas-Peucker
                pts = np.array(path, dtype=np.float64)
                if len(pts) > 2:
                    simplified = measure.approximate_polygon(pts, tolerance=rdp_tolerance_px)
                    if len(simplified) < 2:
                        simplified = np.vstack([pts[0], pts[-1]])
                else:
                    simplified = pts

                coords = [px_to_lonlat(p[0], p[1]) for p in simplified]
                if len(coords) >= 2:
                    lines.append(coords)

        return lines

    def _link_collinear_gaps(
        self,
        G: nx.Graph,
        prob_map: np.ndarray | None,
        max_gap_px: float = 18.0,
        cos_threshold: float = 0.76,
    ) -> int:
        """
        Bridge broken road ends caused by shadow/canopy occlusion when endpoints
        are close and their outward branch tangents point toward each other.
        """
        endpoints = [n for n, d in G.degree() if d == 1]
        if len(endpoints) < 2:
            return 0

        tangents = {ep: self._endpoint_tangent(G, ep) for ep in endpoints}
        pts = np.array(endpoints, dtype=np.float64)
        tree = cKDTree(pts)
        pairs = tree.query_pairs(r=max_gap_px)
        if not pairs:
            return 0

        candidates: list[tuple[float, tuple[int, int], tuple[int, int]]] = []
        for i, j in pairs:
            u, v = endpoints[i], endpoints[j]
            vec = np.array([v[0] - u[0], v[1] - u[1]], dtype=np.float64)
            dist = float(np.linalg.norm(vec))
            if dist < 2.0:
                continue
            unit = vec / dist

            align_u = float(np.dot(tangents[u], unit))
            align_v = float(np.dot(tangents[v], -unit))
            if align_u < cos_threshold or align_v < cos_threshold:
                continue

            try:
                hop_dist = nx.shortest_path_length(G, u, v)
                if hop_dist <= max(6, int(dist * 1.3)):
                    continue
            except nx.NetworkXNoPath:
                pass

            prob_support = 1.0
            if prob_map is not None:
                n_samples = max(int(dist), 3)
                xs = np.clip(
                    np.round(np.linspace(u[0], v[0], n_samples)).astype(int),
                    0,
                    prob_map.shape[1] - 1,
                )
                ys = np.clip(
                    np.round(np.linspace(u[1], v[1], n_samples)).astype(int),
                    0,
                    prob_map.shape[0] - 1,
                )
                mean_prob = float(np.mean(prob_map[ys, xs]))
                if mean_prob < 0.15 and dist > 10.0:
                    continue
                prob_support = 0.5 + mean_prob

            score = (align_u + align_v) * prob_support / dist
            candidates.append((score, u, v))

        candidates.sort(reverse=True, key=lambda x: x[0])
        used: set[tuple[int, int]] = set()
        bridges_added = 0
        for _, u, v in candidates:
            if u in used or v in used:
                continue
            G.add_edge(u, v)
            used.add(u)
            used.add(v)
            bridges_added += 1

        if bridges_added:
            log.info("collinear_gaps_linked", count=bridges_added)
        return bridges_added

    @staticmethod
    def _endpoint_tangent(
        G: nx.Graph, ep: tuple[int, int], walk_steps: int = 6
    ) -> np.ndarray:
        """Compute outward unit tangent vector pointing out of a degree-1 endpoint."""
        curr = ep
        prev = None
        for _ in range(walk_steps):
            nbrs = [n for n in G.neighbors(curr) if n != prev]
            if not nbrs or (curr != ep and G.degree(curr) != 2):
                break
            prev = curr
            curr = nbrs[0]
        vec = np.array([ep[0] - curr[0], ep[1] - curr[1]], dtype=np.float64)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 1e-6 else np.array([0.0, 0.0], dtype=np.float64)

    def shutdown(self) -> None:
        log.info("PostprocessingService shutdown")
