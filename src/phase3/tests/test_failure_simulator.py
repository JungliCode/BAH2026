import unittest
import networkx as nx

from src.phase3.failure_simulator import simulate_node_failure
from src.phase3.models import GatekeeperNode


class TestFailureSimulator(unittest.TestCase):
    def test_simulate_node_failure(self):
        G = nx.Graph()
        G.add_edge(1, 2)
        G.add_edge(2, 3)
        G.add_edge(3, 4)

        # Remove node 2
        nodes_to_remove = [GatekeeperNode(node_id=2, betweenness_score=0.5, rank=1)]

        perturbed_G = simulate_node_failure(G, nodes_to_remove)

        # Original graph unchanged
        self.assertEqual(G.number_of_nodes(), 4)
        self.assertEqual(G.number_of_edges(), 3)

        # Perturbed graph
        self.assertEqual(perturbed_G.number_of_nodes(), 3)
        self.assertEqual(perturbed_G.number_of_edges(), 1)  # edge (3,4) remains
        self.assertFalse(perturbed_G.has_node(2))
        self.assertTrue(perturbed_G.has_edge(3, 4))
        self.assertFalse(perturbed_G.has_edge(1, 2))

    def test_remove_multiple_nodes(self):
        G = nx.Graph()
        G.add_edges_from([(1, 2), (2, 3), (3, 4), (4, 5)])

        nodes_to_remove = [
            GatekeeperNode(node_id=2, betweenness_score=0.5, rank=1),
            GatekeeperNode(node_id=4, betweenness_score=0.4, rank=2),
        ]

        perturbed_G = simulate_node_failure(G, nodes_to_remove)

        self.assertEqual(perturbed_G.number_of_nodes(), 3)
        self.assertFalse(perturbed_G.has_node(2))
        self.assertFalse(perturbed_G.has_node(4))
        self.assertTrue(perturbed_G.has_node(3))
        # Edge 3-4 is removed because 4 is removed
        self.assertFalse(perturbed_G.has_edge(3, 4))

    def test_missing_nodes(self):
        G = nx.Graph()
        G.add_node(1)

        nodes_to_remove = [GatekeeperNode(node_id=99, betweenness_score=0.1, rank=1)]
        perturbed_G = simulate_node_failure(G, nodes_to_remove)

        self.assertEqual(perturbed_G.number_of_nodes(), 1)
        self.assertTrue(perturbed_G.has_node(1))

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            simulate_node_failure("not a graph", [])


if __name__ == "__main__":
    unittest.main()
