import unittest
import networkx as nx

from src.phase3.pipeline import run_phase3_pipeline


class TestPipeline(unittest.TestCase):
    def test_pipeline_execution(self):
        # Create a simple valid graph
        G = nx.Graph()
        G.add_edge(0, 1, weight=1.0)
        G.add_edge(1, 2, weight=1.0)
        G.add_edge(2, 3, weight=1.0)

        results = run_phase3_pipeline(G)

        self.assertIn("report", results)
        self.assertIn("gatekeepers", results)
        self.assertIn("simulation_results", results)

        # Should simulate for k=1 since graph has 4 nodes and default K's are [1, 5, 10]
        # (Though config has [1, 5, 10], this graph only has 4 nodes, so it'll skip 5 and 10)
        sim_results = results["simulation_results"]
        self.assertIn(1, sim_results)
        self.assertNotIn(5, sim_results)
        self.assertNotIn(10, sim_results)


if __name__ == "__main__":
    unittest.main()
