import numpy as np
import networkx as nx
from typing import List, Dict, Any, Optional
from skimage import morphology

from src.services.base import BaseService
from src.utils.logger import get_logger

log = get_logger(__name__, component="postprocessing_service")

class PostprocessingService(BaseService):
    def initialize(self) -> None:
        log.info("PostprocessingService initialized")
        
    def run(self, mask: np.ndarray, metadata: Optional[Dict[str, Any]] = None) -> Any:
        """
        Takes a binary road mask and extracts vectorised LineString features.
        Returns a PostprocessingResult containing features, cleaned_mask, and skeleton.
        """
        # Morphological Cleaning
        # Convert mask to boolean and clean
        mask_bool = mask.astype(bool)
        cleaned = morphology.remove_small_objects(mask_bool, min_size=50)
        skeleton = morphology.skeletonize(cleaned)
        
        # Get bbox from metadata if available, otherwise use a default normalized bbox (0, 0, W, H)
        h, w = skeleton.shape
        bbox = metadata.get("bbox") if metadata and "bbox" in metadata else (0.0, 0.0, float(w), float(h))
        
        linestrings = self._trace_skeleton(skeleton, bbox)
        
        features = []
        for line in linestrings:
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": line
                },
                "properties": {
                    "source": "segformer_orchestrator",
                    "highway": "unclassified",
                    "width": 5.0
                }
            })
            
        log.info(f"Postprocessing extracted {len(features)} road features")
        
        from src.pipeline.models import PostprocessingResult
        return PostprocessingResult(
            features=features,
            cleaned_mask=cleaned.astype(np.uint8),
            skeleton=skeleton.astype(np.uint8)
        )

    def _trace_skeleton(self, skeleton: np.ndarray, bbox: tuple[float, float, float, float]) -> List[List[List[float]]]:
        """
        Converts a boolean skeleton image into a list of geospatial LineStrings.
        """
        h, w = skeleton.shape
        y, x = np.nonzero(skeleton)
        pixel_set = set(zip(x, y))
        
        if not pixel_set:
            return []
            
        G = nx.Graph()
        for px, py in pixel_set:
            G.add_node((px, py))
            # 8-connectivity
            for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                nx_, ny_ = px + dx, py + dy
                if (nx_, ny_) in pixel_set:
                    G.add_edge((px, py), (nx_, ny_))
                    
        lines = []
        
        # Find junctions (degree != 2)
        junctions = set(n for n, d in G.degree() if d != 2)
        
        # Handle pure loops
        for c in nx.connected_components(G):
            if all(G.degree(n) == 2 for n in c):
                junctions.add(next(iter(c)))
                
        visited_edges = set()
        
        def px_to_lonlat(px, py):
            lon = bbox[0] + (px / w) * (bbox[2] - bbox[0])
            lat = bbox[3] - (py / h) * (bbox[3] - bbox[1])
            return [lon, lat]

        for j in junctions:
            for nbr in G.neighbors(j):
                edge = tuple(sorted((j, nbr)))
                if edge in visited_edges:
                    continue
                    
                path = [j, nbr]
                visited_edges.add(edge)
                
                curr = nbr
                prev = j
                while G.degree(curr) == 2:
                    next_nodes = [n for n in G.neighbors(curr) if n != prev]
                    if not next_nodes:
                        break
                    nxt = next_nodes[0]
                    edge = tuple(sorted((curr, nxt)))
                    if edge in visited_edges:
                        break
                    visited_edges.add(edge)
                    path.append(nxt)
                    prev = curr
                    curr = nxt
                    
                coords = [px_to_lonlat(px, py) for px, py in path]
                lines.append(coords)
                
        return lines

    def shutdown(self) -> None:
        log.info("PostprocessingService shutdown")
