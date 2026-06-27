import networkx as nx
from typing import Optional

from src.services.base import BaseService
from src.pipeline.models import AnalysisResult
from src.phase3.pipeline import run_phase3_pipeline
from src.utils.logger import get_logger

log = get_logger(__name__, component="analysis_service")

class AnalysisService(BaseService):
    def initialize(self) -> None:
        log.info("AnalysisService initialized")
        
    def run(self, graph: nx.MultiDiGraph, output_dir: Optional[str] = None) -> AnalysisResult:
        """
        Executes the Phase III network analysis and stress testing pipeline.
        """
        log.info("Starting AnalysisService execution")
        
        # run_phase3_pipeline expects a Graph (it will handle multi-directed graph if needed, 
        # though phase 3 often works best with an undirected equivalent or properly handles directed)
        
        raw_result = run_phase3_pipeline(graph, output_dir=output_dir)
        
        result = AnalysisResult(
            resilience_metrics=raw_result["simulation_results"],
            gatekeeper_nodes=raw_result["gatekeepers"],
            baseline_metrics=raw_result["baseline_metrics"],
            report_markdown=raw_result["report"]
        )
        
        log.info("AnalysisService execution complete")
        return result
        
    def shutdown(self) -> None:
        log.info("AnalysisService shutdown")
