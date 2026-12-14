"""
src/graph/validator.py
=======================
Graph validation — compare our predicted road graph against OSM ground-truth
using geographically matched APLS and spatial buffer precision/recall/IoU.
"""

from __future__ import annotations

import networkx as nx

from src.analysis.evaluation import evaluate_graph_against_osm
from src.utils.logger import get_logger

log = get_logger(__name__, component="graph_validator")


class GraphValidator:
    """
    Validates a predicted road graph against the OSM ground-truth.

    Usage:
        validator = GraphValidator(predicted_G)
        report = validator.validate_against_osm(osm_graphml_path)
    """

    def __init__(self, predicted: nx.MultiDiGraph) -> None:
        self.predicted = predicted

    def validate_against_osm(
        self,
        osm_path,
        n_path_samples: int = 200,
        seed: int = 42,
    ) -> dict:
        """Run full spatial & topological validation suite against OSM GraphML."""
        from src.graph.builder import RoadGraphBuilder

        osm_G = RoadGraphBuilder().build_from_osm_graphml(osm_path)

        log.info(
            "validating",
            pred_nodes=self.predicted.number_of_nodes(),
            osm_nodes=osm_G.number_of_nodes(),
        )

        metrics = evaluate_graph_against_osm(
            self.predicted,
            osm_G,
            apls_samples=n_path_samples,
            seed=seed,
        )
        if metrics["n_apls_pairs"] == 0:
            return {"status": "error", "message": "No geographically matched paths found for comparison"}

        pred_edges = self.predicted.number_of_edges()
        osm_edges = osm_G.number_of_edges()
        edge_coverage = min(pred_edges / (osm_edges + 1), 1.0)

        report = {
            "status": "ok",
            "n_path_samples": metrics["n_apls_pairs"],
            "apls": metrics["apls"],
            "spatial_iou": metrics["iou"],
            "spatial_dice": metrics["dice"],
            "spatial_precision": metrics["precision"],
            "spatial_recall": metrics["recall"],
            "path_length_mae_m": metrics["path_length_mae_m"],
            "path_length_mape_pct": metrics["path_length_mape_pct"],
            "path_length_rmse_m": metrics["path_length_rmse_m"],
            "pred_n_nodes": self.predicted.number_of_nodes(),
            "osm_n_nodes": osm_G.number_of_nodes(),
            "pred_n_edges": pred_edges,
            "osm_n_edges": osm_edges,
            "edge_coverage_ratio": round(edge_coverage, 4),
        }
        log.info("validation_complete", **report)
        return report
