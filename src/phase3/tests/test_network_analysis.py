import unittest
import networkx as nx

from src.phase3.network_analysis import analyze_network
from src.phase3.models import NetworkMetrics


class TestNetworkAnalysis(unittest.TestCase):
    def test_connected_graph(self):
        G = nx.Graph()
        G.add_edge(1, 2, weight=2.0)
        G.add_edge(2, 3, weight=4.0)

        metrics = analyze_network(G)

        self.assertIsInstance(metrics, NetworkMetrics)
        self.assertTrue(metrics.is_connected)
        self.assertEqual(metrics.num_connected_components, 1)

        # Paths: 1-2 (2), 2-3 (4), 1-3 (6). Sum = 12. Pairs = 3. Avg = 4.
        self.assertAlmostEqual(metrics.average_shortest_path_length, 4.0)

        # Efficiency: 1/2 + 1/4 + 1/6 = 0.5 + 0.25 + 0.1666 = 0.91666. For 3 pairs (6 directed pairs).
        # efficiency_sum = 2 * (1/2 + 1/4 + 1/6) = 1.83333333333333
        # E = 1.83333333333333 / (3 * 2) = 0.305555555555555
        self.assertAlmostEqual(metrics.global_network_efficiency, 0.305555555555555)

    def test_disconnected_graph_lcc(self):
        G = nx.Graph()
        # LCC
        G.add_edge(1, 2, weight=2.0)
        G.add_edge(2, 3, weight=4.0)
        # Disconnected component
        G.add_node(4)

        metrics = analyze_network(G)

        self.assertFalse(metrics.is_connected)
        self.assertEqual(metrics.num_connected_components, 2)

        # Avg SPL should be strictly on the LCC (nodes 1, 2, 3) -> 4.0
        self.assertAlmostEqual(metrics.average_shortest_path_length, 4.0)

        # Global efficiency should include node 4 (pairs involving 4 have inf dist -> 1/inf = 0)
        # efficiency_sum = 1.83333333333333 (from nodes 1,2,3).
        # N = 4. N*(N-1) = 12.
        # E = 1.83333333333333 / 12 = 0.15277777777777
        self.assertAlmostEqual(metrics.global_network_efficiency, 0.15277777777777)

    def test_empty_graph(self):
        G = nx.Graph()
        metrics = analyze_network(G)
        self.assertFalse(metrics.is_connected)
        self.assertEqual(metrics.num_connected_components, 0)
        self.assertEqual(metrics.average_shortest_path_length, 0.0)
        self.assertEqual(metrics.global_network_efficiency, 0.0)

    def test_single_node_graph(self):
        G = nx.Graph()
        G.add_node(1)
        metrics = analyze_network(G)
        self.assertTrue(metrics.is_connected)
        self.assertEqual(metrics.num_connected_components, 1)
        self.assertEqual(metrics.average_shortest_path_length, 0.0)
        self.assertEqual(metrics.global_network_efficiency, 0.0)

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            analyze_network("not a graph")


if __name__ == "__main__":
    unittest.main()
