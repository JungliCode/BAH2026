"""
src/preprocessing/tiler.py
===========================
GeoTIFF → 512×512 tile extractor with configurable overlap.

Key behaviours:
  • Reads multi-band Sentinel-2 GeoTIFFs via Rasterio
  • Extracts tiles with stride = tile_size - overlap (default 64 px)
  • Saves paired (image, mask) tiles to processed/tiles/
  • Stores tile metadata (bbox, scene_id, crs) as JSON sidecar
  • Skips already-processed scenes (idempotent)
  • Logs tile counts and wall-time per scene

Usage:
    from src.preprocessing.tiler import SceneTiler
    tiler = SceneTiler()
    tiler.tile_scene(Path("data/raw/sentinel2/scene.SAFE"))
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Generator

import numpy as np
import rasterio
from rasterio.transform import Affine
from rasterio.windows import Window

from src.config.constants import TILE_OVERLAP, TILE_SIZE, TILE_STRIDE
from src.config.paths import PATHS
from src.utils.logger import get_logger

log = get_logger(__name__, component="tiler")


@dataclass
class TileMetadata:
    """Metadata stored as JSON sidecar alongside each tile image."""
    tile_id: str
    scene_id: str
    row: int
    col: int
    bbox_wgs84: tuple[float, float, float, float]  # (W, S, E, N)
    pixel_bounds: tuple[int, int, int, int]          # (px_left, px_top, px_right, px_bottom)
    crs: str
    n_bands: int
    tile_size: int


class SceneTiler:
    """
    Extracts overlapping 512×512 tiles from a Sentinel-2 or DeepGlobe GeoTIFF.

    Tile naming convention:
        {scene_id}_r{row:04d}_c{col:04d}.npy   — image array (H, W, C)
        {scene_id}_r{row:04d}_c{col:04d}_meta.json
    """

    def __init__(
        self,
        tile_size: int = TILE_SIZE,
        overlap: int = TILE_OVERLAP,
        out_dir: Path | None = None,
    ) -> None:
        self.tile_size = tile_size
        self.overlap = overlap
        self.stride = tile_size - overlap
        self.out_dir = out_dir or PATHS.processed.tiles_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)

    # ── Public API ────────────────────────────────────────────────────────────

    def tile_scene(self, scene_path: Path, mask_path: Path | None = None) -> list[Path]:
        """
        Tile a single GeoTIFF scene. If mask_path is provided, tiles the mask
        in sync with the image so they remain spatially aligned.

        Returns list of saved tile paths.
        """
        scene_id = scene_path.stem
        log.info("tiling_scene", scene=scene_id, tile_size=self.tile_size, overlap=self.overlap)

        saved: list[Path] = []

        with rasterio.open(scene_path) as src:
            n_rows = max(1, (src.height - self.overlap) // self.stride)
            n_cols = max(1, (src.width - self.overlap) // self.stride)

            log.info("scene_dimensions", h=src.height, w=src.width, tiles=n_rows * n_cols)

            for row in range(n_rows):
                for col in range(n_cols):
                    tile_id = f"{scene_id}_r{row:04d}_c{col:04d}"
                    img_path = self.out_dir / f"{tile_id}.npy"

                    if img_path.exists():
                        saved.append(img_path)
                        continue

                    window = self._make_window(row, col, src.height, src.width)
                    tile_arr = self._read_tile(src, window)

                    # Skip tiles that are entirely nodata / black
                    if self._is_nodata(tile_arr):
                        continue

                    np.save(img_path, tile_arr)

                    # Save mask tile if available
                    if mask_path is not None:
                        self._save_mask_tile(mask_path, window, tile_id)

                    # JSON sidecar
                    meta = TileMetadata(
                        tile_id=tile_id,
                        scene_id=scene_id,
                        row=row,
                        col=col,
                        bbox_wgs84=self._window_bbox(src.transform, window, src.crs.to_epsg()),
                        pixel_bounds=(window.col_off, window.row_off,
                                      window.col_off + window.width,
                                      window.row_off + window.height),
                        crs=str(src.crs),
                        n_bands=src.count,
                        tile_size=self.tile_size,
                    )
                    self._save_meta(tile_id, meta)
                    saved.append(img_path)

        log.info("tiling_done", scene=scene_id, n_tiles=len(saved))
        return saved

    def tile_all_scenes(self) -> int:
        """Tile every GeoTIFF in raw/sentinel2/. Returns total tile count."""
        total = 0
        for scene_path in sorted(PATHS.raw.sentinel2.rglob("*.tif")):
            tiles = self.tile_scene(scene_path)
            total += len(tiles)
        log.info("all_scenes_tiled", total_tiles=total)
        return total

    # ── Internal Helpers ──────────────────────────────────────────────────────

    def _make_window(self, row: int, col: int, h: int, w: int) -> Window:
        """Compute rasterio Window, clamping at image edges."""
        row_off = row * self.stride
        col_off = col * self.stride
        tile_h = min(self.tile_size, h - row_off)
        tile_w = min(self.tile_size, w - col_off)
        return Window(col_off, row_off, tile_w, tile_h)

    def _read_tile(self, src: rasterio.DatasetReader, window: Window) -> np.ndarray:
        """Read all bands for a window. Returns array (H, W, C) float32 [0, 1]."""
        arr = src.read(window=window)                    # (C, H, W)
        arr = arr.astype(np.float32)

        # Pad to exact tile size if tile is at the edge
        if arr.shape[1] < self.tile_size or arr.shape[2] < self.tile_size:
            padded = np.zeros((arr.shape[0], self.tile_size, self.tile_size), dtype=np.float32)
            padded[:, :arr.shape[1], :arr.shape[2]] = arr
            arr = padded

        # Normalise to [0, 1] using Sentinel-2 typical range
        arr = np.clip(arr / 10000.0, 0.0, 1.0)
        return arr.transpose(1, 2, 0)                    # (H, W, C)

    def _save_mask_tile(self, mask_path: Path, window: Window, tile_id: str) -> None:
        """Save corresponding mask tile as binary uint8 .npy."""
        mask_out = PATHS.processed.masks_dir / f"{tile_id}_mask.npy"
        with rasterio.open(mask_path) as msrc:
            mask_arr = msrc.read(1, window=window).astype(np.uint8)
            if mask_arr.shape[0] < self.tile_size or mask_arr.shape[1] < self.tile_size:
                padded = np.zeros((self.tile_size, self.tile_size), dtype=np.uint8)
                padded[:mask_arr.shape[0], :mask_arr.shape[1]] = mask_arr
                mask_arr = padded
        np.save(mask_out, mask_arr)

    def _save_meta(self, tile_id: str, meta: TileMetadata) -> None:
        meta_path = self.out_dir / f"{tile_id}_meta.json"
        with open(meta_path, "w") as f:
            json.dump(asdict(meta), f, indent=2)

    @staticmethod
    def _is_nodata(tile: np.ndarray, nodata_threshold: float = 0.98) -> bool:
        """Return True if >98% of pixels are zero (nodata / black)."""
        return float(np.mean(tile == 0)) > nodata_threshold

    @staticmethod
    def _window_bbox(
        transform: Affine,
        window: Window,
        src_epsg: int,
    ) -> tuple[float, float, float, float]:
        """Compute WGS84 bbox of a rasterio Window."""
        from src.utils.geo_utils import get_transformer, WGS84_EPSG

        x_min, y_max = transform * (window.col_off, window.row_off)
        x_max, y_min = transform * (window.col_off + window.width, window.row_off + window.height)

        if src_epsg != WGS84_EPSG:
            t = get_transformer(src_epsg, WGS84_EPSG)
            x_min, y_min = t.transform(x_min, y_min)
            x_max, y_max = t.transform(x_max, y_max)

        return (x_min, y_min, x_max, y_max)
