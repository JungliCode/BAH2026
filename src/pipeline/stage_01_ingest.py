"""
src/pipeline/stage_01_ingest.py
================================
Stage 1 — Data Ingestion

Orchestrates all data acquisition in order:
  1. Sentinel-2 L2A scenes (Copernicus) — monsoon-aware
  2. OpenStreetMap road network (OSMnx)
  3. DeepGlobe road dataset (Kaggle)
  4. Bhuvan DEM tiles (NRSC)
  5. [Optional] Resourcesat LISS-IV (if credentials available)

Run:
    make download
    rr pipeline run --stage 1
    python -m src.pipeline.stage_01_ingest

Idempotent — already-downloaded files are skipped.
"""

from __future__ import annotations

import sys
import time

from src.config.paths import PATHS
from src.ingestion.osm_fetcher import OSMFetcher, fetch_bengaluru_osm
from src.ingestion.sentinel_downloader import SentinelDownloader, download_bengaluru_scenes
from src.utils.logger import get_logger, setup_logging

log = get_logger(__name__, component="stage_01_ingest")


def run(year: int = 2023, skip_sentinel: bool = False) -> dict:
    """
    Run all ingestion steps. Returns a summary dict.

    Args:
        year:           Year to download Sentinel-2 data for
        skip_sentinel:  True in CI/dev where we don't have Copernicus credentials
    """
    setup_logging()
    PATHS.ensure_all()

    log.info("=== STAGE 1: DATA INGESTION ===", year=year)
    t0 = time.time()
    summary: dict[str, dict] = {}

    # ── Step 1: Sentinel-2 ────────────────────────────────────────────────────
    if not skip_sentinel:
        try:
            log.info("step_1_sentinel2")
            paths = download_bengaluru_scenes(year=year)
            summary["sentinel2"] = {"status": "ok", "n_files": len(paths)}
        except Exception as exc:
            log.error("sentinel2_failed", error=str(exc))
            summary["sentinel2"] = {"status": "failed", "error": str(exc)}
    else:
        log.info("sentinel2_skipped")
        summary["sentinel2"] = {"status": "skipped"}

    # ── Step 2: OSM ───────────────────────────────────────────────────────────
    try:
        log.info("step_2_osm")
        G = fetch_bengaluru_osm()
        summary["osm"] = {
            "status": "ok",
            "n_nodes": G.number_of_nodes(),
            "n_edges": G.number_of_edges(),
        }
    except Exception as exc:
        log.error("osm_failed", error=str(exc))
        summary["osm"] = {"status": "failed", "error": str(exc)}

    # ── Step 3: DeepGlobe (Kaggle) ────────────────────────────────────────────
    try:
        log.info("step_3_deepglobe")
        from src.ingestion.deepglobe_loader import DeepGlobeLoader
        loader = DeepGlobeLoader()
        result = loader.download()
        summary["deepglobe"] = result
    except Exception as exc:
        log.error("deepglobe_failed", error=str(exc))
        summary["deepglobe"] = {"status": "failed", "error": str(exc)}

    # ── Step 4: Bhuvan DEM ────────────────────────────────────────────────────
    try:
        log.info("step_4_bhuvan_dem")
        from src.ingestion.dem_fetcher import DEMFetcher
        fetcher = DEMFetcher()
        result = fetcher.fetch()
        summary["bhuvan_dem"] = result
    except Exception as exc:
        log.error("bhuvan_dem_failed", error=str(exc))
        summary["bhuvan_dem"] = {"status": "failed", "error": str(exc)}

    elapsed = time.time() - t0
    log.info("=== STAGE 1 COMPLETE ===", elapsed_s=round(elapsed, 1), summary=summary)
    return summary


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Stage 1: Data Ingestion")
    parser.add_argument("--year", type=int, default=2023)
    parser.add_argument("--skip-sentinel", action="store_true")
    args = parser.parse_args()
    result = run(year=args.year, skip_sentinel=args.skip_sentinel)
    sys.exit(0 if all(v.get("status") in ("ok", "skipped") for v in result.values()) else 1)
