import unittest
from src.phase3.resilience import evaluate_resilience
from src.phase3.models import NetworkMetrics, ResilienceMetrics


class TestResilience(unittest.TestCase):
    def test_evaluate_resilience_standard(self):
        baseline = NetworkMetrics(
            is_connected=True,
            num_connected_components=1,
            average_shortest_path_length=10.0,
            global_network_efficiency=0.5,
        )
        perturbed = NetworkMetrics(
            is_connected=False,
            num_connected_components=2,
            average_shortest_path_length=20.0,  # distance doubled
            global_network_efficiency=0.1,  # efficiency dropped
        )

        resilience = evaluate_resilience(baseline, perturbed)

        self.assertIsInstance(resilience, ResilienceMetrics)
        self.assertEqual(resilience.required_resilience_index, 0.5)  # 10 / 20
        self.assertEqual(resilience.global_efficiency_ratio, 0.2)  # 0.1 / 0.5

    def test_evaluate_resilience_zero_perturbed_length(self):
        baseline = NetworkMetrics(True, 1, 10.0, 0.5)
        perturbed = NetworkMetrics(True, 1, 0.0, 0.0)

        resilience = evaluate_resilience(baseline, perturbed)

        self.assertEqual(resilience.required_resilience_index, 0.0)
        self.assertEqual(resilience.global_efficiency_ratio, 0.0)

    def test_evaluate_resilience_zero_baseline_efficiency(self):
        baseline = NetworkMetrics(True, 1, 0.0, 0.0)
        perturbed = NetworkMetrics(True, 1, 0.0, 0.0)

        resilience = evaluate_resilience(baseline, perturbed)

        self.assertEqual(resilience.required_resilience_index, 0.0)
        self.assertEqual(resilience.global_efficiency_ratio, 0.0)

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            evaluate_resilience("not metrics", "not metrics either")


if __name__ == "__main__":
    unittest.main()
