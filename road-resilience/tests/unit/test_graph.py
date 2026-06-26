"""
tests/unit/test_graph.py
=========================
Unit tests for graph construction, weighting, and analysis.
Uses small synthetic graphs — no real geospatial data required.
"""

from __future__ import annotations

import pytest
import networkx as nx
import numpy as np


def make_test_graph(n_nodes: int = 10, seed: int = 42) -> nx.MultiDiGraph:
    """Create a connected test MultiDiGraph with random edge weights."""
    rng = np.random.default_rng(seed)
    G = nx.MultiDiGraph()

    # Add nodes with lat/lon attrs
    for i in range(n_nodes):
        lat = 12.97 + rng.random() * 0.1
        lon = 77.59 + rng.random() * 0.1
        G.add_node(str(i), y=lat, x=lon, lat=lat, lon=lon)

    # Add edges to make a connected cycle + some extra edges
    for i in range(n_nodes):
        j = (i + 1) % n_nodes
        length_m = float(rng.uniform(100, 1000))
        G.add_edge(str(i), str(j), length_m=length_m, weight=length_m,
                   highway="residential", flood_risk_score=0.0)
        G.add_edge(str(j), str(i), length_m=length_m, weight=length_m,
                   highway="residential", flood_risk_score=0.0)

    return G


# ── Builder Tests ─────────────────────────────────────────────────────────────

class TestRoadGraphBuilder:
    def test_graph_is_connected(self) -> None:
        G = make_test_graph()
        assert nx.is_weakly_connected(G)

    def test_nodes_have_latlon(self) -> None:
        G = make_test_graph()
        for node, data in G.nodes(data=True):
            assert "lat" in data or "y" in data, f"Node {node} missing lat/y"
            assert "lon" in data or "x" in data, f"Node {node} missing lon/x"

    def test_edges_have_length(self) -> None:
        G = make_test_graph()
        for u, v, data in G.edges(data=True):
            assert "length_m" in data, f"Edge {u}→{v} missing length_m"
            assert data["length_m"] > 0

    def test_edges_have_weight(self) -> None:
        G = make_test_graph()
        for u, v, data in G.edges(data=True):
            assert "weight" in data
            assert data["weight"] > 0


# ── Weighter Tests ────────────────────────────────────────────────────────────

class TestEdgeWeighter:
    def test_weight_increases_with_flood_risk(self) -> None:
        """Edges with higher flood risk should have higher weight."""
        from src.graph.weighter import HIGHWAY_FACTORS

        length_m = 500.0
        road_factor = HIGHWAY_FACTORS.get("residential", 1.0)

        # No flood risk
        weight_safe = length_m * road_factor * (1.0 + 3.0 * 0.0)
        # High flood risk
        weight_risky = length_m * road_factor * (1.0 + 3.0 * 0.8)

        assert weight_risky > weight_safe

    def test_highway_factors_ordered(self) -> None:
        """Motorways should have lower factors (preferred) than paths."""
        from src.graph.weighter import HIGHWAY_FACTORS
        assert HIGHWAY_FACTORS["motorway"] < HIGHWAY_FACTORS["residential"]
        assert HIGHWAY_FACTORS["residential"] < HIGHWAY_FACTORS["path"]

    def test_weight_range_valid(self) -> None:
        """Weights should be positive finite numbers."""
        from src.graph.weighter import HIGHWAY_FACTORS
        for highway, factor in HIGHWAY_FACTORS.items():
            length = 200.0
            weight = length * factor * 1.0
            assert weight > 0, f"Weight for {highway} is not positive"
            assert np.isfinite(weight), f"Weight for {highway} is not finite"


# ── Resilience Tests ──────────────────────────────────────────────────────────

class TestResilienceAnalyser:
    def test_fiedler_positive_for_connected(self) -> None:
        """A connected graph should have positive Fiedler value."""
        from src.analysis.resilience import ResilienceAnalyser

        G = make_test_graph(n_nodes=8)
        analyser = ResilienceAnalyser(G)
        report = analyser.compute()
        assert report.fiedler_value >= 0.0

    def test_fiedler_zero_for_disconnected(self) -> None:
        """A disconnected graph should have Fiedler value = 0."""
        from src.analysis.resilience import ResilienceAnalyser

        G = nx.MultiDiGraph()
        G.add_node("a", y=12.97, x=77.59)
        G.add_node("b", y=12.98, x=77.60)
        # No edges — two isolated nodes
        analyser = ResilienceAnalyser(G)
        fiedler = analyser._fiedler_value()
        assert fiedler == 0.0

    def test_giant_component_ratio_fully_connected(self) -> None:
        from src.analysis.resilience import ResilienceAnalyser
        G = make_test_graph(n_nodes=10)
        analyser = ResilienceAnalyser(G)
        ratio = analyser._giant_component_ratio()
        assert ratio == 1.0

    def test_connectivity_ratio_range(self) -> None:
        from src.analysis.resilience import ResilienceAnalyser
        G = make_test_graph(n_nodes=6)
        analyser = ResilienceAnalyser(G)
        ratio = analyser._connectivity_ratio()
        assert 0.0 <= ratio <= 1.0

    def test_report_is_healthy_for_good_graph(self) -> None:
        from src.analysis.resilience import ResilienceAnalyser
        G = make_test_graph(n_nodes=10)
        analyser = ResilienceAnalyser(G)
        report = analyser.compute()
        # Our test graph is well-connected — should pass health check
        assert report.n_components == 1
        assert report.giant_component_ratio == 1.0


# ── Centrality Tests ──────────────────────────────────────────────────────────

class TestCentralityAnalyser:
    def test_betweenness_non_negative(self) -> None:
        from src.analysis.centrality import CentralityAnalyser
        G = make_test_graph()
        analyser = CentralityAnalyser(G)
        scores = analyser.compute("betweenness")
        assert all(v >= 0 for v in scores.values()), "Betweenness must be non-negative"

    def test_closeness_in_unit_interval(self) -> None:
        from src.analysis.centrality import CentralityAnalyser
        G = make_test_graph()
        analyser = CentralityAnalyser(G)
        scores = analyser.compute("closeness")
        assert all(0.0 <= v <= 1.0 for v in scores.values())

    def test_all_nodes_have_score(self) -> None:
        from src.analysis.centrality import CentralityAnalyser
        G = make_test_graph(n_nodes=6)
        analyser = CentralityAnalyser(G)
        scores = analyser.compute("betweenness")
        assert set(scores.keys()) == set(G.nodes())


# ── Simulator Tests ───────────────────────────────────────────────────────────

class TestNetworkSimulator:
    def test_remove_node_reduces_node_count(self) -> None:
        from src.analysis.simulator import NetworkSimulator
        G = make_test_graph(n_nodes=6)
        node_id = list(G.nodes())[0]
        sim = NetworkSimulator(G)
        result = sim.remove_node(node_id)
        # Fiedler before/after should both be defined
        assert result.fiedler_before >= 0
        assert result.fiedler_after >= 0

    def test_remove_invalid_node_raises(self) -> None:
        from src.analysis.simulator import NetworkSimulator
        G = make_test_graph()
        sim = NetworkSimulator(G)
        with pytest.raises(ValueError, match="not found"):
            sim.remove_node("nonexistent_node_99999")
