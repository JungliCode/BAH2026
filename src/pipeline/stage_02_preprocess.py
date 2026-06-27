"""
src/pipeline/stage_02_preprocess.py
===================================
1. Extract Sentinel-2 .SAFE.zip files
2. Create True Color Image (TCI) GeoTIFFs
3. Rasterize OSM vectors to create Road Masks
4. Tile them into 512x512 patches for SegFormer.
"""

import zipfile
import shutil
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import rasterize
import geopandas as gpd

from src.config.paths import PATHS
from src.config.constants import DEFAULT_ROAD_WIDTH_M
from src.preprocessing.tiler import SceneTiler
from src.utils.logger import get_logger

log = get_logger(__name__, component="stage_02_preprocess")

import subprocess

def extract_zip(zip_path: Path, out_dir: Path) -> Path:
    log.info("extracting", path=zip_path.name)
    subprocess.run(["unzip", "-q", "-o", str(zip_path), "-d", str(out_dir)], check=True)
    return out_dir / zip_path.stem

def find_tci_jp2(safe_dir: Path) -> Path | None:
    """Find the 10m True Color Image (TCI) jp2 file."""
    for p in safe_dir.rglob("*_TCI_10m.jp2"):
        return p
    return None

def create_osm_mask(image_path: Path, osm_geojson: Path, out_mask: Path) -> None:
    log.info("rasterizing_osm_mask", image=image_path.name)
    
    # Load road lines
    gdf = gpd.read_file(osm_geojson)
    
    with rasterio.open(image_path) as src:
        # Reproject roads to match the image CRS
        if gdf.crs != src.crs:
            gdf = gdf.to_crs(src.crs)
            
        # Buffer lines to polygons based on road width
        # Note: In EPSG:326xx CRS, buffer is in meters.
        gdf['geometry'] = gdf.geometry.buffer(DEFAULT_ROAD_WIDTH_M / 2.0)
        
        shapes = [(geom, 1) for geom in gdf.geometry]
        
        mask = rasterize(
            shapes=shapes,
            out_shape=(src.height, src.width),
            transform=src.transform,
            fill=0,
            all_touched=True,
            dtype=np.uint8
        )
        
        profile = src.profile
        profile.update(count=1, dtype=rasterio.uint8, driver='GTiff')
        
        with rasterio.open(out_mask, 'w', **profile) as dst:
            dst.write(mask, 1)

def run() -> dict:
    log.info("starting_phase2_preprocessing")
    
    s2_dir = PATHS.raw.sentinel2
    osm_file = PATHS.raw.osm / "bengaluru_roads.geojson"
    
    PATHS.processed.tiles_dir.mkdir(parents=True, exist_ok=True)
    PATHS.processed.masks_dir.mkdir(parents=True, exist_ok=True)
    
    tiler = SceneTiler(out_dir=PATHS.processed.tiles_dir)
    total_tiles = 0
    
    for zip_file in s2_dir.glob("*.SAFE.zip"):
        safe_dir = extract_zip(zip_file, s2_dir)
        tci_path = find_tci_jp2(safe_dir)
        
        if not tci_path:
            log.warning("no_tci_found", safe_dir=safe_dir.name)
            continue
            
        # Create mask
        mask_path = PATHS.processed.root / f"{safe_dir.name}_mask.tif"
        if not mask_path.exists():
            create_osm_mask(tci_path, osm_file, mask_path)
            
        # Tile them
        tiles = tiler.tile_scene(tci_path, mask_path)
        total_tiles += len(tiles)
        
        # Cleanup unzipped large SAFE dir to save space
        shutil.rmtree(safe_dir)
        
    log.info("preprocessing_complete", total_tiles=total_tiles)
    return {"total_tiles": total_tiles}

if __name__ == "__main__":
    run()
