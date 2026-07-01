import json
import time
import typing

import networkx as nx
import numpy as np
import scipy.ndimage as ndi
import torch
from skimage import morphology
from skimage.graph import route_through_array
from shapely.geometry import LineString
from tqdm import tqdm

from src.config.paths import PATHS
from src.pipeline.stage_03_train import Phase2Segformer
from src.utils.logger import get_logger, setup_logging

log = get_logger(__name__, component="stage_05_postprocess")

def trace_skeleton(
    skeleton: np.ndarray, bbox: tuple[float, float, float, float]
) -> list[list[list[float]]]:
    """
    Converts a boolean skeleton image into a list of geospatial LineStrings.
    bbox: (min_lon, min_lat, max_lon, max_lat)
    """
    h, w = skeleton.shape
    y, x = np.nonzero(skeleton)
    pixel_set = set(zip(x, y, strict=False))
    
    if not pixel_set:
        return []
        
    g = nx.Graph()
    for px, py in pixel_set:
        g.add_node((px, py))
        # 8-connectivity
        for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
            nx_, ny_ = px + dx, py + dy
            if (nx_, ny_) in pixel_set:
                g.add_edge((px, py), (nx_, ny_))
                
    lines = []
    
    # Find junctions (degree != 2)
    junctions = set(n for n, d in g.degree() if d != 2)
    
    # Handle pure loops
    for c_raw in nx.connected_components(g):
        c = typing.cast(set[tuple[int, int]], c_raw)
        if all(g.degree[n] == 2 for n in c):
            junctions.add(next(iter(c)))
            
    visited_edges = set()
    
    def px_to_lonlat(px: float, py: float) -> list[float]:
        lon = bbox[0] + (px / w) * (bbox[2] - bbox[0])
        lat = bbox[3] - (py / h) * (bbox[3] - bbox[1])
        return [lon, lat]

    for j in junctions:
        for nbr in g.neighbors(j):
            edge = tuple(sorted((j, nbr)))
            if edge in visited_edges:
                continue
                
            path = [j, nbr]
            visited_edges.add(edge)
            
            curr = nbr
            prev = j
            while g.degree[curr] == 2:
                next_nodes = [n for n in g.neighbors(curr) if n != prev]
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
                
            if len(path) >= 2:
                line = LineString(path)
                simplified = line.simplify(2.0, preserve_topology=True)
                
                # OPTIMAL PRUNING: Only drop short artifacts if they are dead-ends (degree == 1)
                if simplified.length < 5.0:
                    start_node = path[0]
                    end_node = path[-1]
                    if g.degree[start_node] == 1 or g.degree[end_node] == 1:
                        continue
                    
                coords = [px_to_lonlat(px, py) for px, py in simplified.coords]
                lines.append(coords)
            
    return lines

def ai_cost_map_healing(skeleton: typing.Any, prob: typing.Any) -> typing.Any:
    """
    Heals disjoint road fragments in the skeleton by finding the Giant Component
    and using A* pathfinding over a cost map derived from the probability map.
    """
    labeled, num_features = ndi.label(skeleton)
    if num_features <= 1:
        return skeleton
        
    component_sizes = np.bincount(labeled.ravel())
    component_sizes[0] = 0
    giant_label = component_sizes.argmax()
    giant_mask = (labeled == giant_label)
    giant_coords = np.argwhere(giant_mask)
    
    cost_map = 1.0 / (prob + 0.01)
    healed_skeleton = skeleton.copy()
    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]])
    
    for i in range(1, num_features + 1):
        if i == giant_label:
            continue
            
        comp_mask = (labeled == i)
        neighbor_count = ndi.convolve(comp_mask.astype(int), kernel, mode='constant', cval=0)
        endpoints = np.argwhere((comp_mask) & (neighbor_count == 1))
        
        if len(endpoints) == 0:
            endpoints = np.argwhere(comp_mask)
            if len(endpoints) > 0:
                endpoints = [endpoints[0]]
                
        for ep in endpoints:
            diffs = giant_coords - ep
            dists = np.sum(diffs**2, axis=1)
            closest_idx = np.argmin(dists)
            target = tuple(giant_coords[closest_idx])
            
            try:
                path, cost = route_through_array(
                    cost_map, start=tuple(ep), end=target, fully_connected=True
                )
                max_cost_allowed = 15.0 * len(path)
                if cost < max_cost_allowed:
                    for py, px in path:
                        healed_skeleton[py, px] = True
            except ValueError:
                pass
                
    return typing.cast(np.ndarray, morphology.skeletonize(healed_skeleton))

def run() -> dict:
    setup_logging()
    log.info("=== STAGE 5: POSTPROCESSING & SKELETONIZATION ===")
    t0 = time.time()
    
    model_path = PATHS.checkpoints.root / "segformer_sentinel_phase2.pth"
    if not model_path.exists():
        raise FileNotFoundError(f"Model not found at {model_path}")
        
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    log.info("loading_model", device=str(device))
    
    model = Phase2Segformer()
    state_dict = torch.load(model_path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict, strict=False)
    model.to(device)
    model.eval()
    
    import math
    def num2deg(xtile: int, ytile: int, zoom: int) -> tuple[float, float]:
        n = 2.0 ** zoom
        lon_deg = xtile / n * 360.0 - 180.0
        lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * ytile / n)))
        lat_deg = math.degrees(lat_rad)
        return (lon_deg, lat_deg)

    test_images_dir = PATHS.raw.root / "test_images"
    if not test_images_dir.exists():
        log.warning("No test images found", path=str(test_images_dir))
        return {"status": "no_images"}
        
    image_files = list(test_images_dir.glob("*.jpg"))
    log.info("found_test_images", count=len(image_files))
    
    # We stored the zoom and locations in the download script
    zoom = 15
    locations = {
        "bengaluru_electronic_city":  (12.8399, 77.6770),
        "bengaluru_silk_board":       (12.9166, 77.6233),
        "bengaluru_whitefield":       (12.9698, 77.7499),
        "bengaluru_mg_road":          (12.9752, 77.6085),
        "bengaluru_bellandur_lake":   (12.9279, 77.6762),
        "bengaluru_yelahanka":        (13.1007, 77.5963),
        "bengaluru_koramangala":      (12.9352, 77.6245),
    }
    
    def deg2num(lat_deg: float, lon_deg: float, zoom: int) -> tuple[int, int]:
        lat_rad = math.radians(lat_deg)
        n = 2.0 ** zoom
        xtile = int((lon_deg + 180.0) / 360.0 * n)
        ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
        return (xtile, ytile)

    import cv2

    all_linestrings = []
    
    # Process images
    for img_path in tqdm(image_files, desc="Inferring & Skeletonising"):
        name = img_path.stem
        if name not in locations:
            continue
            
        lat, lon = locations[name]
        x, y = deg2num(lat, lon, zoom)
        
        # Calculate bbox
        lon_min, lat_max = num2deg(x, y, zoom)
        lon_max, lat_min = num2deg(x+1, y+1, zoom)
        bbox = (lon_min, lat_min, lon_max, lat_max)
            
        # Load image (H, W, C)
        image = cv2.imread(str(img_path))
        if image is None:
            continue
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Preprocess matching dataset logic
        image = np.transpose(image, (2, 0, 1))
            
        image = image.astype(np.float32) / 255.0
            
        mean = np.array([0.485, 0.456, 0.406]).reshape(3, 1, 1)
        std = np.array([0.229, 0.224, 0.225]).reshape(3, 1, 1)
        image = (image - mean) / std
        
        image_tensor = torch.tensor(image, dtype=torch.float32).unsqueeze(0).to(device)
        
        with torch.no_grad():
            logits = model(image_tensor)
            # Ensure logits size matches original image size
            logits = torch.nn.functional.interpolate(
                logits, size=(256, 256), mode='bilinear', align_corners=False
            )
            prob = torch.sigmoid(logits).squeeze().cpu().numpy()
            
        # Morphological Cleaning
        # The tiles from ArcGis are 256x256, so skeleton will be 256x256
        raw_mask = (prob > 0.50).astype(np.uint8)
        
        if raw_mask.sum() > (0.9 * raw_mask.size) or raw_mask.sum() == 0:
             raw_mask = (prob < 0.40).astype(np.uint8)
             
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            cleaned = morphology.remove_small_objects(
                raw_mask.astype(bool), min_size=50
            )  # smaller size since tiles are 256x256
        skeleton = morphology.skeletonize(cleaned)
        
        # AI Cost-Map Topology Healing
        skeleton = ai_cost_map_healing(skeleton, prob)
        
        # Extract vectors
        lines = trace_skeleton(skeleton, bbox)
        all_linestrings.extend(lines)
        
    log.info("vectorisation_complete", total_lines=len(all_linestrings))
    
    # Save to GeoJSON
    out_dir = PATHS.outputs.geojson_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "roads_vectorised.geojson"
    
    features = []
    for line in all_linestrings:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": line
            },
            "properties": {
                "source": "segformer_phase2",
                "highway": "unclassified",
                "width": 5.0
            }
        })
        
    fc = {
        "type": "FeatureCollection",
        "features": features
    }
    
    with open(out_path, "w") as f:
        json.dump(fc, f)
        
    elapsed = time.time() - t0
    summary = {
        "status": "ok",
        "lines_extracted": len(all_linestrings),
        "elapsed_s": round(elapsed, 1),
        "saved_to": str(out_path)
    }
    log.info("=== STAGE 5 COMPLETE ===", **summary)
    return summary

if __name__ == "__main__":
    run()
