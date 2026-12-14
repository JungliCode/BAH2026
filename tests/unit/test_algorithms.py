"""
tests/unit/test_algorithms.py
=============================
Unit tests for upgraded segmentation, postprocessing, graph healing,
spectral resilience, gatekeeper impact, Motter-Lai cascade, Ghosh-Boyd
optimizer, Yen's k-shortest resilient routing, and spatial APLS evaluation.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock

import networkx as nx
import numpy as np
import torch


def _make_barbell_multidigraph() -> nx.MultiDiGraph:
    """Two 4-node cliques joined by a single bridge articulation node 'b'."""
    G = nx.MultiDiGraph()
    coords = {
        "a1": (12.9700, 77.5900),
        "a2": (12.9705, 77.5900),
        "a3": (12.9702, 77.5906),
        "b": (12.9702, 77.5915),
        "c1": (12.9702, 77.5924),
        "c2": (12.9700, 77.5930),
        "c3": (12.9705, 77.5930),
    }
    for n, (lat, lon) in coords.items():
        G.add_node(n, y=lat, x=lon, lat=lat, lon=lon)

    edges = [
        ("a1", "a2"), ("a2", "a3"), ("a3", "a1"),
        ("a3", "b"), ("b", "c1"),
        ("c1", "c2"), ("c2", "c3"), ("c3", "c1"),
    ]
    for u, v in edges:
        G.add_edge(u, v, length_m=100.0, weight=100.0, flood_risk_score=0.0, highway="residential")
        G.add_edge(v, u, length_m=100.0, weight=100.0, flood_risk_score=0.0, highway="residential")
    return G


class TestUpgradedAlgorithms(unittest.TestCase):
    def test_soft_cldice_and_topology_loss(self) -> None:
        from src.models.losses import SoftclDiceLoss, TopologyCombinedLoss

        target = torch.zeros((1, 32, 32), dtype=torch.long)
        target[:, 15:17, 4:28] = 1

        good_logits = torch.full((1, 2, 32, 32), -4.0)
        good_logits[:, 1, 15:17, 4:28] = 4.0
        good_logits[:, 0, 15:17, 4:28] = -4.0

        bad_logits = torch.full((1, 2, 32, 32), -4.0)
        bad_logits[:, 1, 4:6, 4:28] = 4.0
        bad_logits[:, 0, 4:6, 4:28] = -4.0

        cl_loss = SoftclDiceLoss()
        joint_loss = TopologyCombinedLoss()
        l_good = float(cl_loss(good_logits, target))
        l_bad = float(cl_loss(bad_logits, target))
        self.assertLess(l_good, l_bad)
        self.assertGreaterEqual(float(joint_loss(good_logits, target)), 0.0)

    def test_tiled_hann_inference(self) -> None:
        from src.models.predictor import RoadNetworkPredictor

        dummy_model = MagicMock()
        dummy_model.device = torch.device("cpu")
        dummy_model.eval = MagicMock()
        dummy_model.side_effect = lambda x: torch.cat(
            [torch.zeros_like(x[:, :1, ::4, ::4]), torch.ones_like(x[:, :1, ::4, ::4]) * 2.0],
            dim=1,
        )

        predictor = RoadNetworkPredictor(dummy_model)
        img = np.full((640, 640, 3), 128, dtype=np.uint8)
        prob = predictor.predict_proba_tiled(img, tile_size=512, overlap=64, tta=True)
        self.assertEqual(prob.shape, (640, 640))
        self.assertTrue(np.all(prob > 0.8))
        self.assertTrue(np.all(prob <= 1.0))

    def test_postprocessing_contracts_chains_and_links_collinear_gaps(self) -> None:
        from src.services.postprocessing import PostprocessingService

        svc = PostprocessingService()
        # Two collinear horizontal road segments with an 8-px occlusion gap in the middle
        prob = np.zeros((100, 140), dtype=np.float32)
        prob[48:52, 10:60] = 0.9
        prob[48:52, 68:125] = 0.9
        prob[49:51, 60:68] = 0.25  # faint shadowed gap
        mask = (prob > 0.5).astype(np.uint8)

        res = svc.run(mask, metadata={"prob_map": prob})
        # Simplified collinear chain should yield 1-2 features instead of ~100 pixel segments
        self.assertGreater(len(res.features), 0)
        self.assertLessEqual(len(res.features), 4)

    def test_kdtree_healing_bridges_closest_boundary_nodes(self) -> None:
        from src.graph.healing import heal_graph_components

        G = nx.MultiDiGraph()
        # Component 1: long road going far west, right endpoint at 77.59000
        G.add_node("c1_far", y=12.9700, x=77.5800)
        G.add_node("c1_edge", y=12.9700, x=77.59000)
        G.add_edge("c1_far", "c1_edge", length_m=1000.0, weight=1000.0)
        # Component 2: left endpoint 3m away from c1_edge, far east node at 77.6000
        G.add_node("c2_far", y=12.9700, x=77.6000)
        G.add_node("c2_edge", y=12.9700, x=77.590025)
        G.add_edge("c2_edge", "c2_far", length_m=1000.0, weight=1000.0)

        added = heal_graph_components(G, max_bridge_m=5.0)
        self.assertEqual(added, 1)
        self.assertTrue(nx.is_weakly_connected(G))

    def test_resilience_lcc_fiedler_and_gatekeeper_impact(self) -> None:
        from src.analysis.gatekeeper import GatekeeperAnalyser
        from src.analysis.resilience import ResilienceAnalyser

        G = _make_barbell_multidigraph()
        G.add_node("iso", y=12.9800, x=77.6000)  # disconnected isolated node

        rep = ResilienceAnalyser(G).compute()
        self.assertEqual(rep.fiedler_value, 0.0)
        self.assertGreater(rep.lcc_fiedler_value, 0.0)
        self.assertGreater(rep.articulation_points_count, 0)

        ranked = GatekeeperAnalyser(G).rank(top_n=5)
        self.assertGreater(len(ranked), 0)
        bridge_nodes = [r for r in ranked if r["node_id"] in {"a3", "b", "c1"}]
        self.assertTrue(any(r["is_articulation"] and r["removal_impact"] > 0 for r in bridge_nodes))

    def test_cascade_percolation_and_spectral_optimizer(self) -> None:
        from src.analysis.optimizer import NetworkOptimizer
        from src.analysis.simulator import NetworkSimulator

        G = _make_barbell_multidigraph()
        sim = NetworkSimulator(G)
        cascade = sim.simulate_cascade("b", alpha=0.25)
        self.assertGreaterEqual(cascade.total_failed_nodes, 1)
        self.assertLessEqual(cascade.lcc_ratio_after, cascade.lcc_ratio_before)

        perc = sim.percolation_curve(steps=5, strategy="targeted")
        self.assertGreater(perc["robustness_r"], 0.0)
        self.assertLessEqual(perc["robustness_r"], 1.0)

        opt = NetworkOptimizer(G).recommend_upgrades(budget_k=2, min_dist_m=10.0, max_dist_m=1000.0)
        self.assertGreater(len(opt["recommended_links"]), 0)
        self.assertGreater(opt["fiedler_after"], opt["fiedler_before"])
        self.assertGreater(len(opt["bridge_reinforcements"]), 0)

    def test_spatial_apls_evaluation_rejects_shifted_graph(self) -> None:
        from src.analysis.evaluation import evaluate_graph_against_osm

        G_osm = _make_barbell_multidigraph()
        exact = evaluate_graph_against_osm(G_osm, G_osm, apls_samples=10)
        self.assertEqual(exact["iou"], 100.0)
        self.assertEqual(exact["apls"], 100.0)

        # Shift predicted graph ~1.1 km north so node count matches but spatial overlap is 0
        G_shifted = nx.MultiDiGraph()
        for n, d in G_osm.nodes(data=True):
            G_shifted.add_node(n, y=d["y"] + 0.01, x=d["x"], lat=d["y"] + 0.01, lon=d["x"])
        for u, v, d in G_osm.edges(data=True):
            G_shifted.add_edge(u, v, **d)

        shifted = evaluate_graph_against_osm(G_shifted, G_osm, apls_samples=10)
        self.assertEqual(shifted["iou"], 0.0)
        self.assertEqual(shifted["apls"], 0.0)

    def test_yens_alternative_resilient_paths(self) -> None:
        from src.services.graph_service import GraphService

        G = nx.MultiDiGraph()
        for n, (lat, lon) in [
            ("s", (12.970, 77.590)),
            ("m1", (12.971, 77.591)),
            ("m2", (12.969, 77.591)),
            ("t", (12.970, 77.592)),
        ]:
            G.add_node(n, y=lat, x=lon)
        # Upper path is shorter but flooded; lower path is slightly longer but dry
        for u, v, w, risk in [
            ("s", "m1", 100.0, 0.9),
            ("m1", "t", 100.0, 0.9),
            ("s", "m2", 120.0, 0.0),
            ("m2", "t", 120.0, 0.0),
        ]:
            G.add_edge(u, v, length_m=w, weight=w, flood_risk_score=risk)
            G.add_edge(v, u, length_m=w, weight=w, flood_risk_score=risk)

        gs = GraphService()
        gs.graph = G
        routes = gs.get_alternative_paths("s", "t", k=2, risk_penalty=2.0)
        self.assertEqual(len(routes), 2)
        self.assertEqual(routes[0]["nodes"], ["s", "m2", "t"])
        self.assertEqual(routes[0]["max_flood_risk"], 0.0)


if __name__ == "__main__":
    unittest.main()
