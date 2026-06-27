#!/usr/bin/env python3
"""
scripts/validate_pipeline.py

Standalone execution script that validates the complete end-to-end pipeline 
using a specified satellite image.

Features:
- Executes the full pipeline via PipelineOrchestrator
- Creates a timestamped output directory
- Saves all intermediate artifacts (masks, skeleton, graphs, heatmaps, reports)
- Records execution time for every stage
- Stops gracefully on failure and reports the exact failed stage
"""

import sys
import argparse
import time
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
import networkx as nx

from src.pipeline.orchestrator import PipelineOrchestrator
from src.utils.logger import get_logger, setup_logging
from src.graph.serialiser import GraphSerialiser

log = get_logger("validate_pipeline")

def save_image_artifact(array: np.ndarray, path: Path, is_binary: bool = False):
    """Utility to save numpy arrays as images."""
    if array is None:
        return
    if is_binary:
        # Scale 0/1 to 0/255
        array = array * 255
    cv2.imwrite(str(path), array)

def validate_pipeline(image_path: Path):
    setup_logging()
    
    if not image_path.exists():
        log.error(f"Image not found at {image_path}")
        sys.exit(1)
        
    # Create timestamped output directory
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    out_dir = Path(f"outputs/validation_{image_path.stem}_{timestamp}")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    log.info(f"=== E2E Pipeline Validation Started ===")
    log.info(f"Input Image: {image_path}")
    log.info(f"Output Directory: {out_dir}")
    
    # Save a copy of the original image
    shutil.copy(image_path, out_dir / "00_original_image.jpg")
    
    orchestrator = PipelineOrchestrator()
    orchestrator.initialize_all()
    
    # Dummy metadata for the pipeline if required (using a default bbox for Bengaluru)
    metadata = {
        "bbox": (77.5, 12.9, 77.6, 13.0),
        "crs": "EPSG:4326"
    }
    
    try:
        log.info("Executing E2E Pipeline...")
        t0 = time.time()
        
        # We manually step through or run the orchestrator and inspect the result
        result = orchestrator.run(image_path, metadata=metadata, output_dir=str(out_dir))
        
        elapsed = time.time() - t0
        
        # 1. Save Predicted Road Mask
        if result.road_mask is not None:
            save_image_artifact(result.road_mask, out_dir / "01_predicted_road_mask.png", is_binary=True)
            log.info("Saved predicted road mask")
            
        # 2. Save Cleaned Mask & Skeleton
        if result.postprocessing is not None:
            if result.postprocessing.cleaned_mask is not None:
                save_image_artifact(result.postprocessing.cleaned_mask, out_dir / "02_cleaned_mask.png", is_binary=True)
                log.info("Saved cleaned mask")
            if result.postprocessing.skeleton is not None:
                save_image_artifact(result.postprocessing.skeleton, out_dir / "03_skeleton_visualization.png", is_binary=True)
                log.info("Saved skeleton visualization")
                
            # Save GeoJSON features
            features_path = out_dir / "04_road_features.geojson"
            with open(features_path, "w") as f:
                json.dump({"type": "FeatureCollection", "features": result.postprocessing.features}, f)
            log.info("Saved vectorised road features")
            
        # 3. Save Road Graph
        if result.graph is not None:
            GraphSerialiser.save_graphml(result.graph, out_dir / "05_road_graph.graphml")
            log.info("Saved road graph")
            
        # 4. Save Analysis Report (Resilience + Gatekeepers)
        if result.analysis_report is not None:
            report_path = out_dir / "06_resilience_report.json"
            report_data = {
                "resilience_metrics": {k: v.__dict__ for k, v in result.analysis_report.resilience_metrics.items()},
                "gatekeeper_nodes": [n.__dict__ for n in result.analysis_report.gatekeeper_nodes],
                "baseline_metrics": result.analysis_report.baseline_metrics.__dict__
            }
            with open(report_path, "w") as f:
                json.dump(report_data, f, indent=2)
            log.info("Saved resilience report JSON")
            
        # Always save execution metadata
        with open(out_dir / "07_execution_metadata.json", "w") as f:
            json.dump(result.execution_metadata, f, indent=2)
            log.info("Saved execution metadata log")
                
        # Now check if it failed midway
        if result.status.startswith("failed"):
            log.error(f"Pipeline execution failed at some stage! Reason: {result.status}")
            sys.exit(1)
            
        log.info(f"Pipeline executed successfully in {elapsed:.2f}s")

                
    except Exception as e:
        log.error(f"Validation script encountered an unexpected error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        orchestrator.shutdown_all()
        log.info(f"=== E2E Pipeline Validation Completed ===")
        log.info(f"Check outputs at: {out_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate E2E Pipeline")
    parser.add_argument("image", type=str, help="Path to the satellite image")
    args = parser.parse_args()
    
    image_path = Path(args.image)
    validate_pipeline(image_path)
