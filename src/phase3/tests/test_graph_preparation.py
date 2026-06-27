import math
import unittest
import networkx as nx

from src.phase3.graph_preparation import prepare_graph
from src.phase3.config import DEFAULT_EDGE_WEIGHT


class TestGraphPreparation(unittest.TestCase):
    def test_valid_graph_deep_copy(self):
        G = nx.Graph()
        G.add_node(1, x=0, y=0, road_type="highway")
        G.add_node(2, x=3, y=4, elevation=100)
        G.add_edge(1, 2, weight=10.0, speed_limit=60)

        baseline = prepare_graph(G)

        self.assertIsNot(G, baseline)
        self.assertEqual(list(baseline.nodes), list(G.nodes))

        # Ensure deep copy: modifying baseline shouldn't affect G
        baseline.nodes[1]["x"] = 99
        self.assertEqual(G.nodes[1]["x"], 0)

        baseline.edges[1, 2]["speed_limit"] = 120
        self.assertEqual(G.edges[1, 2]["speed_limit"], 60)

        # Check attribute preservation
        self.assertEqual(baseline.nodes[1]["road_type"], "highway")
        self.assertEqual(baseline.nodes[2]["elevation"], 100)

        # Check graph integrity
        self.assertEqual(G.number_of_nodes(), baseline.number_of_nodes())
        self.assertEqual(G.number_of_edges(), baseline.number_of_edges())

    def test_missing_weight_euclidean(self):
        G = nx.Graph()
        G.add_node("A", x=0, y=0)
        G.add_node("B", x=3, y=4)
        G.add_edge("A", "B")  # Missing weight

        baseline = prepare_graph(G)
        self.assertEqual(baseline.edges["A", "B"]["weight"], 5.0)

    def test_missing_weight_no_coords(self):
        G = nx.Graph()
        G.add_node(1)
        G.add_node(2)
        G.add_edge(1, 2, some_attr="value")

        baseline = prepare_graph(G)
        self.assertEqual(baseline.edges[1, 2]["weight"], DEFAULT_EDGE_WEIGHT)
        self.assertEqual(baseline.edges[1, 2]["some_attr"], "value")

    def test_invalid_coordinates(self):
        G = nx.Graph()
        G.add_node(1, x=float("inf"), y=0)
        G.add_node(2, x=3, y=4)
        G.add_edge(1, 2)

        baseline = prepare_graph(G)
        self.assertEqual(baseline.edges[1, 2]["weight"], DEFAULT_EDGE_WEIGHT)

        G2 = nx.Graph()
        G2.add_node(1, x="invalid", y=0)
        G2.add_node(2, x=3, y=4)
        G2.add_edge(1, 2)

        baseline2 = prepare_graph(G2)
        self.assertEqual(baseline2.edges[1, 2]["weight"], DEFAULT_EDGE_WEIGHT)

    def test_invalid_type_input(self):
        with self.assertRaises(TypeError) as context:
            prepare_graph("not a graph")
        self.assertIn("Input must be a NetworkX Graph instance", str(context.exception))

    def test_empty_graph(self):
        with self.assertRaises(ValueError) as context:
            prepare_graph(nx.Graph())
        self.assertIn("Input graph must contain at least one node", str(context.exception))

    def test_invalid_node_identifier(self):
        G = nx.Graph()
        G.add_node(3.14)
        with self.assertRaises(ValueError) as context:
            prepare_graph(G)
        self.assertIn("unsupported identifier type", str(context.exception))

    def test_directed_and_multigraph(self):
        # DiGraph
        DG = nx.DiGraph()
        DG.add_node(1, x=0, y=0)
        DG.add_node(2, x=0, y=10)
        DG.add_edge(1, 2)

        bDG = prepare_graph(DG)
        self.assertTrue(bDG.is_directed())
        self.assertEqual(bDG.edges[1, 2]["weight"], 10.0)

        # MultiGraph
        MG = nx.MultiGraph()
        MG.add_node(1, x=0, y=0)
        MG.add_node(2, x=3, y=4)
        MG.add_edge(1, 2, key="edge1", weight=10.0)
        MG.add_edge(1, 2, key="edge2")

        bMG = prepare_graph(MG)
        self.assertTrue(bMG.is_multigraph())
        self.assertEqual(bMG.edges[1, 2, "edge1"]["weight"], 10.0)
        self.assertEqual(bMG.edges[1, 2, "edge2"]["weight"], 5.0)


if __name__ == "__main__":
    unittest.main()
