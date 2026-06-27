import networkx as nx
from typing import List, Dict, Any

from src.services.base import BaseService
from src.graph.builder import RoadGraphBuilder
from src.graph.weighter import EdgeWeighter
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_service")

class GraphService(BaseService):
    def initialize(self) -> None:
        log.info("GraphService initialized")
        
    def run(self, features: List[Dict[str, Any]]) -> nx.MultiDiGraph:
        """
        Takes vectorised road features and returns a weighted NetworkX graph.
        """
        log.info(f"Building graph from {len(features)} features")
        
        # Build raw graph
        builder = RoadGraphBuilder()
        G = builder.build_from_features(features)
        
        # Weight edges
        log.info("Weighting edges")
        weighter = EdgeWeighter(G)
        G = weighter.weight_all_edges()
        
        log.info("Graph construction and weighting complete")
        return G
        
    def shutdown(self) -> None:
        log.info("GraphService shutdown")
