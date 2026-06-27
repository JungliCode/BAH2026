"""
src/phase3/config.py
====================
Configuration parameters for Phase III: Network Analysis & Stress Testing.

Provides central definitions for algorithm parameters, display options,
and default fallback values to ensure no magic numbers appear in code.
"""

from typing import List

# Top K gatekeeper nodes to simulate ablation on
TOP_K_VALUES: List[int] = [1, 5, 10]

# Default edge weight if euclidean distance cannot be computed and no weight exists
DEFAULT_EDGE_WEIGHT: float = 1.0

# Visualization and heatmap settings
HEATMAP_CMAP: str = "RdYlGn_r"  # Green -> Yellow -> Red
HEATMAP_ALPHA: float = 0.8
NODE_SIZE_BASE: int = 10
NODE_SIZE_MULTIPLIER: int = 100

# Centrality Normalization
NORMALIZE_CENTRALITY: bool = True

# Numerical Stability
EPSILON: float = 1e-12
