"""
src/phase3/resilience.py
========================
Module 5: Resilience Evaluation

Computes resilience scores by comparing the network performance metrics
of a perturbed graph against the baseline graph.

Responsibilities:
    - Input: Baseline NetworkMetrics and Perturbed NetworkMetrics.
    - Output: Strongly-typed ResilienceMetrics object.
    - Does NOT interact with NetworkX graphs directly.
"""

import logging
from src.phase3.models import NetworkMetrics, ResilienceMetrics

log = logging.getLogger("phase3.resilience")


def evaluate_resilience(
    baseline_metrics: NetworkMetrics, perturbed_metrics: NetworkMetrics
) -> ResilienceMetrics:
    """
    Evaluates the resilience index and global network efficiency ratio.

    Inputs:
        baseline_metrics (NetworkMetrics): Metrics before ablation.
        perturbed_metrics (NetworkMetrics): Metrics after ablation.

    Outputs:
        ResilienceMetrics: An object containing required index and complementary ratio.

    Formulas:
        Required Resilience Index (R) = L_baseline / L_perturbed
        Global Efficiency Ratio (E_r) = E_perturbed / E_baseline

    Time Complexity:
        O(1)

    Exceptions Raised:
        TypeError: If inputs are not NetworkMetrics.
    """
    if not isinstance(baseline_metrics, NetworkMetrics) or not isinstance(
        perturbed_metrics, NetworkMetrics
    ):
        log.error("Invalid inputs. Both arguments must be NetworkMetrics objects.")
        raise TypeError("evaluate_resilience requires NetworkMetrics objects as inputs.")

    from src.phase3.config import EPSILON

    # 1. Compute Required Resilience Index: L_baseline / L_perturbed
    L_baseline = baseline_metrics.average_shortest_path_length
    L_perturbed = perturbed_metrics.average_shortest_path_length

    if L_perturbed > EPSILON:
        resilience_index = L_baseline / L_perturbed
    else:
        # If L_perturbed is 0 (e.g., 0 or 1 node left), the ratio is undefined.
        log.warning(
            "Perturbed average shortest path length is near 0. Setting Resilience Index to 0.0."
        )
        resilience_index = 0.0

    # 2. Compute Global Efficiency Ratio: E_perturbed / E_baseline
    E_baseline = baseline_metrics.global_network_efficiency
    E_perturbed = perturbed_metrics.global_network_efficiency

    if E_baseline > EPSILON:
        efficiency_ratio = E_perturbed / E_baseline
    else:
        # If baseline efficiency is 0, the ratio is undefined.
        log.warning("Baseline global efficiency is near 0. Setting Efficiency Ratio to 0.0.")
        efficiency_ratio = 0.0

    log.info(
        f"Resilience evaluated. Resilience Index: {resilience_index:.4f}, Efficiency Ratio: {efficiency_ratio:.4f}"
    )

    return ResilienceMetrics(
        required_resilience_index=resilience_index,
        global_efficiency_ratio=efficiency_ratio,
        baseline_average_path=L_baseline,
        perturbed_average_path=L_perturbed,
        baseline_efficiency=E_baseline,
        perturbed_efficiency=E_perturbed,
    )
