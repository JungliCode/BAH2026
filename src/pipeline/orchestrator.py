import time
import cv2
from pathlib import Path
from typing import Optional, Dict, Any

from src.pipeline.models import PipelineResult
from src.services.segmentation import SegmentationService
from src.services.postprocessing import PostprocessingService
from src.services.graph import GraphService
from src.services.analysis import AnalysisService
from src.utils.logger import get_logger, setup_logging

log = get_logger(__name__, component="orchestrator")

class PipelineOrchestrator:
    """
    Coordinates the E2E pipeline by chaining independent services.
    Ensures services are initialized once and shut down safely.
    """
    def __init__(self):
        self.segmentation = SegmentationService(phase=2)
        self.postprocessing = PostprocessingService()
        self.graph = GraphService()
        self.analysis = AnalysisService()
        
    def initialize_all(self):
        log.info("Initializing all pipeline services...")
        self.segmentation.initialize()
        self.postprocessing.initialize()
        self.graph.initialize()
        self.analysis.initialize()
        log.info("All services initialized.")
        
    def shutdown_all(self):
        log.info("Shutting down all pipeline services...")
        self.segmentation.shutdown()
        self.postprocessing.shutdown()
        self.graph.shutdown()
        self.analysis.shutdown()
        log.info("All services shut down.")
        
    def run(self, image_path: Path, metadata: Optional[Dict[str, Any]] = None, output_dir: Optional[str] = None) -> PipelineResult:
        setup_logging()
        log.info(f"=== Starting E2E Pipeline for {image_path.name} ===")
        t0 = time.time()
        
        result = PipelineResult(status="running")
        
        try:
            # 1. Load Image
            if not image_path.exists():
                raise FileNotFoundError(f"Image not found at {image_path}")
            
            image = cv2.imread(str(image_path))
            if image is None:
                raise ValueError(f"Failed to decode image at {image_path}")
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # 2. Segmentation
            log.info("Running Segmentation Service")
            t_stage = time.time()
            mask = self.segmentation.run(image)
            result.road_mask = mask
            result.execution_metadata["time_segmentation_s"] = round(time.time() - t_stage, 2)
            
            # 3. Postprocessing
            log.info("Running Postprocessing Service")
            t_stage = time.time()
            post_meta = dict(metadata) if metadata else {}
            prob_map = getattr(self.segmentation, "last_prob_map", None)
            if prob_map is not None:
                post_meta["prob_map"] = prob_map
            post_result = self.postprocessing.run(mask, metadata=post_meta)
            result.postprocessing = post_result
            result.execution_metadata["time_postprocessing_s"] = round(time.time() - t_stage, 2)
            
            # 4. Graph Construction
            log.info("Running Graph Service")
            t_stage = time.time()
            is_cartesian = metadata.get("is_cartesian", False) if metadata else False
            road_graph = self.graph.run(post_result.features, is_cartesian=is_cartesian)
            result.graph = road_graph
            result.execution_metadata["time_graph_s"] = round(time.time() - t_stage, 2)
            
            # 5. Analysis
            log.info("Running Analysis Service")
            t_stage = time.time()
            analysis_report = self.analysis.run(road_graph, output_dir=output_dir)
            result.analysis_report = analysis_report
            result.execution_metadata["time_analysis_s"] = round(time.time() - t_stage, 2)
            
            result.status = "success"
            
        except Exception as e:
            log.error(f"Pipeline failed: {str(e)}", exc_info=True)
            result.status = f"failed: {str(e)}"
            
        elapsed = time.time() - t0
        result.execution_metadata["time_total_s"] = round(elapsed, 2)
        
        log.info(f"=== Pipeline Finished [{result.status}] in {elapsed:.2f}s ===")
        return result

# Helper for a single run
def run_pipeline(image_path: Path, metadata: Optional[Dict[str, Any]] = None, output_dir: Optional[str] = None) -> PipelineResult:
    orchestrator = PipelineOrchestrator()
    orchestrator.initialize_all()
    try:
        return orchestrator.run(image_path, metadata, output_dir)
    finally:
        orchestrator.shutdown_all()
