import unittest
import networkx as nx

from src.phase3.criticality_analysis import rank_gatekeeper_nodes
from src.phase3.models import GatekeeperNode


class TestCriticalityAnalysis(unittest.TestCase):
    def test_rank_gatekeeper_nodes_basic(self):
        # Create a simple line graph 1-2-3
        G = nx.Graph()
        G.add_edge(1, 2, weight=1.0)
        G.add_edge(2, 3, weight=1.0)

        nodes = rank_gatekeeper_nodes(G)

        self.assertEqual(len(nodes), 3)
        self.assertIsInstance(nodes[0], GatekeeperNode)

        # Node 2 is the bridge, should have highest betweenness
        self.assertEqual(nodes[0].node_id, 2)
        self.assertEqual(nodes[0].rank, 1)
        self.assertGreater(nodes[0].betweenness_score, nodes[1].betweenness_score)

    def test_weighted_betweenness(self):
        G = nx.Graph()
        # Star graph where center is C
        G.add_edge("A", "C", weight=10.0)
        G.add_edge("B", "C", weight=10.0)
        G.add_edge("D", "C", weight=10.0)
        # But A and B are connected by a much shorter edge
        G.add_edge("A", "B", weight=1.0)

        nodes = rank_gatekeeper_nodes(G)
        self.assertEqual(nodes[0].rank, 1)

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            rank_gatekeeper_nodes("not a graph")

    def test_empty_graph(self):
        with self.assertRaises(ValueError) as context:
            rank_gatekeeper_nodes(nx.Graph())
        self.assertIn("empty graph", str(context.exception))

    def test_disconnected_graph(self):
        G = nx.Graph()
        G.add_edge(1, 2, weight=1.0)
        G.add_edge(3, 4, weight=1.0)

        nodes = rank_gatekeeper_nodes(G)
        self.assertEqual(len(nodes), 4)

    def test_one_node_graph(self):
        G = nx.Graph()
        G.add_node(1)
        nodes = rank_gatekeeper_nodes(G)
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0].betweenness_score, 0.0)

    def test_zero_edges_graph(self):
        G = nx.Graph()
        G.add_nodes_from([1, 2, 3])
        nodes = rank_gatekeeper_nodes(G)
        self.assertEqual(len(nodes), 3)
        for n in nodes:
            self.assertEqual(n.betweenness_score, 0.0)

    def test_stable_ranking(self):
        G = nx.Graph()
        # A triangle has equal centrality for all nodes
        G.add_edge(2, 3, weight=1.0)
        G.add_edge(1, 2, weight=1.0)
        G.add_edge(1, 3, weight=1.0)

        nodes = rank_gatekeeper_nodes(G)
        # Should be sorted by node_id ascending since scores are equal
        self.assertEqual(nodes[0].node_id, 1)
        self.assertEqual(nodes[1].node_id, 2)
        self.assertEqual(nodes[2].node_id, 3)

    def test_invalid_edge_weights(self):
        G = nx.Graph()
        G.add_edge(1, 2, weight=-1.0)  # Negative
        with self.assertRaises(ValueError) as context:
            rank_gatekeeper_nodes(G)
        self.assertIn("non-positive weight", str(context.exception))

        G2 = nx.Graph()
        G2.add_edge(1, 2, weight=float("inf"))
        with self.assertRaises(ValueError) as context:
            rank_gatekeeper_nodes(G2)
        self.assertIn("infinite or NaN", str(context.exception))

        G3 = nx.Graph()
        G3.add_edge(1, 2, weight="not a number")
        with self.assertRaises(ValueError) as context:
            rank_gatekeeper_nodes(G3)
        self.assertIn("non-numeric weight", str(context.exception))


if __name__ == "__main__":
    unittest.main()
