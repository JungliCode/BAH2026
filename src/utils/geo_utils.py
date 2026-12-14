"""
src/utils/geo_utils.py
======================
Geospatial utility functions: CRS transforms, bbox helpers,
pixel-to-latlon conversion, and AOI helpers.

All functions are pure (no side-effects) for easy testing.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pyproj
from pyproj import Transformer
from shapely.geometry import box, mapping, shape
from shapely.ops import transform as shapely_transform

if TYPE_CHECKING:
    from shapely.geometry.base import BaseGeometry

from src.config.constants import BENGALURU_CRS_EPSG, WGS84_EPSG


# ── CRS Helpers ───────────────────────────────────────────────────────────────

def get_transformer(src_epsg: int, dst_epsg: int, always_xy: bool = True) -> Transformer:
    """Return a cached pyproj Transformer between two EPSG codes."""
    return Transformer.from_crs(
        f"EPSG:{src_epsg}",
        f"EPSG:{dst_epsg}",
        always_xy=always_xy,
    )


def reproject_geometry(
    geom: "BaseGeometry",
    src_epsg: int,
    dst_epsg: int,
) -> "BaseGeometry":
    """Reproject a Shapely geometry from src_epsg to dst_epsg."""
    transformer = get_transformer(src_epsg, dst_epsg)
    return shapely_transform(transformer.transform, geom)


def bbox_to_wgs84(
    west: float, south: float, east: float, north: float, src_epsg: int
) -> tuple[float, float, float, float]:
    """
    Convert a bounding box from src_epsg to WGS84 (EPSG:4326).
    Returns (west, south, east, north) in decimal degrees.
    """
    geom = box(west, south, east, north)
    reprojected = reproject_geometry(geom, src_epsg, WGS84_EPSG)
    return reprojected.bounds   # (minx, miny, maxx, maxy) = (W, S, E, N)


# ── Pixel ↔ Latlon Conversions ────────────────────────────────────────────────

def pixel_to_latlon(
    row: int,
    col: int,
    transform: "rasterio.transform.Affine",  # type: ignore[name-defined]
    src_epsg: int = WGS84_EPSG,
) -> tuple[float, float]:
    """
    Convert pixel (row, col) to (latitude, longitude) using a rasterio Affine transform.
    """
    x, y = transform * (col + 0.5, row + 0.5)   # centre of pixel
    if src_epsg != WGS84_EPSG:
        t = get_transformer(src_epsg, WGS84_EPSG)
        lon, lat = t.transform(x, y)
    else:
        lon, lat = x, y
    return lat, lon


def latlon_to_pixel(
    lat: float,
    lon: float,
    transform: "rasterio.transform.Affine",  # type: ignore[name-defined]
    dst_epsg: int = WGS84_EPSG,
) -> tuple[int, int]:
    """Convert (lat, lon) to pixel (row, col) using the inverse of a rasterio Affine."""
    if dst_epsg != WGS84_EPSG:
        t = get_transformer(WGS84_EPSG, dst_epsg)
        x, y = t.transform(lon, lat)
    else:
        x, y = lon, lat
    col, row = ~transform * (x, y)
    return int(row), int(col)


# ── Metric Distance ───────────────────────────────────────────────────────────

def haversine_distance(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """
    Haversine great-circle distance between two WGS84 points.
    Returns distance in metres.
    """
    R = 6_371_000.0   # Earth radius in metres
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def geodesic_length_m(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Geodesic distance using pyproj (more accurate than Haversine for long segments)."""
    geod = pyproj.Geod(ellps="WGS84")
    _, _, dist = geod.inv(lon1, lat1, lon2, lat2)
    return abs(dist)


# ── Tile Geometry ─────────────────────────────────────────────────────────────

def tile_bounds(
    tile_row: int,
    tile_col: int,
    tile_size: int,
    stride: int,
    scene_transform: "rasterio.transform.Affine",  # type: ignore[name-defined]
    scene_crs: int,
) -> tuple[float, float, float, float]:
    """
    Return the WGS84 bounding box of a specific tile (row, col) within a scene.
    """
    px_west = tile_col * stride
    px_north = tile_row * stride
    px_east = px_west + tile_size
    px_south = px_north + tile_size

    # Top-left and bottom-right pixel centres
    x_west, y_north = scene_transform * (px_west, px_north)
    x_east, y_south = scene_transform * (px_east, px_south)

    if scene_crs != WGS84_EPSG:
        t = get_transformer(scene_crs, WGS84_EPSG)
        x_west, y_north = t.transform(x_west, y_north)
        x_east, y_south = t.transform(x_east, y_south)

    return (x_west, y_south, x_east, y_north)   # (W, S, E, N)


# ── GeoJSON Helpers ───────────────────────────────────────────────────────────

def make_feature(
    geometry: "BaseGeometry",
    properties: dict | None = None,
) -> dict:
    """Wrap a Shapely geometry in a GeoJSON Feature dict."""
    return {
        "type": "Feature",
        "geometry": mapping(geometry),
        "properties": properties or {},
    }


def make_feature_collection(features: list[dict]) -> dict:
    """Wrap a list of GeoJSON Feature dicts in a FeatureCollection."""
    return {
        "type": "FeatureCollection",
        "features": features,
    }


# ── Flood Risk ────────────────────────────────────────────────────────────────

def compute_flood_risk_score(
    elevation_m: float,
    mean_elevation_m: float = 920.0,
    slope_deg: float | None = None,
    sink_depth_m: float = 0.0,
) -> float:
    """
    Normalised flood risk score in [0, 1].
    Combines elevation deficit below city datum with optional local terrain
    flatness/sink depth (TWI proxy: flat low-lying sinks trap monsoon runoff).
    """
    delta = max(mean_elevation_m - elevation_m, 0.0)
    elev_term = 1.0 - math.exp(-delta / 30.0) if delta > 0 else 0.0
    if slope_deg is None and sink_depth_m <= 0.0:
        return float(np.clip(elev_term, 0.0, 1.0))

    # Flat terrain (< 2 deg slope) + local depression increases ponding risk
    flatness = math.exp(-max(slope_deg or 0.0, 0.0) / 3.0)
    sink_term = 1.0 - math.exp(-max(sink_depth_m, 0.0) / 5.0)
    combined = 0.55 * elev_term + 0.25 * flatness + 0.20 * sink_term
    return float(np.clip(combined, 0.0, 1.0))
