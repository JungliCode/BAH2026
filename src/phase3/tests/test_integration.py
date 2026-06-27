import unittest
import networkx as nx

from src.phase3.graph_preparation import prepare_graph
from src.phase3.criticality_analysis import rank_gatekeeper_nodes
from src.phase3.failure_simulator import simulate_node_failure
from src.phase3.network_analysis import analyze_network
from src.phase3.resilience import evaluate_resilience


class TestIntegration(unittest.TestCase):
    def test_pipeline_integration(self):
        """
        Tests the integration of all modules in the Phase III pipeline.

        Pipeline:
        Prepare Graph -> Criticality Analysis -> Failure Simulation
        -> Network Analysis -> Resilience Evaluation
        """
        # 1. Provide an input graph
        G_raw = nx.Graph()
        # A star graph around node 0, plus a separate link
        G_raw.add_edge(0, 1, weight=1.0)
        G_raw.add_edge(0, 2, weight=1.0)
        G_raw.add_edge(0, 3, weight=1.0)
        G_raw.add_edge(3, 4, weight=1.0)

        # 2. Graph Preparation (Module 1)
        baseline_G = prepare_graph(G_raw)
        self.assertEqual(baseline_G.number_of_nodes(), 5)

        # 3. Criticality Analysis (Module 2)
        ranked_nodes = rank_gatekeeper_nodes(baseline_G)
        self.assertEqual(len(ranked_nodes), 5)
        # Node 0 is obviously the central hub
        self.assertEqual(ranked_nodes[0].node_id, 0)

        # 4. Failure Simulation (Module 3) - Ablate Top-1
        top_1 = ranked_nodes[:1]
        perturbed_G = simulate_node_failure(baseline_G, top_1)

        # The baseline graph must remain unchanged
        self.assertEqual(baseline_G.number_of_nodes(), 5)
        self.assertTrue(baseline_G.has_node(0))

        # The perturbed graph should lose node 0
        self.assertEqual(perturbed_G.number_of_nodes(), 4)
        self.assertFalse(perturbed_G.has_node(0))

        # 5. Network Analysis (Module 4)
        baseline_metrics = analyze_network(baseline_G)
        perturbed_metrics = analyze_network(perturbed_G)

        self.assertTrue(baseline_metrics.is_connected)
        self.assertFalse(perturbed_metrics.is_connected)
        self.assertEqual(
            perturbed_metrics.num_connected_components, 3
        )  # Nodes 1, 2, and edge (3,4)

        # 6. Resilience Evaluation (Module 5)
        resilience = evaluate_resilience(baseline_metrics, perturbed_metrics)

        self.assertIsNotNone(resilience)
        # Global efficiency ratio should be significantly lower because the hub was destroyed
        self.assertLess(resilience.global_efficiency_ratio, 1.0)
        self.assertTrue(resilience.baseline_average_path > 0)
        self.assertTrue(
            resilience.perturbed_average_path > 0
        )  # LCC is (3,4) which has path length 1.0


if __name__ == "__main__":
    unittest.main()
