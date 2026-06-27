from __future__ import annotations

import networkx as nx
import numpy as np
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AnalysisResult:
    """Strongly-typed result returned from the AnalysisService (Phase III)."""
    resilience_metrics: Dict[int, Any]
    gatekeeper_nodes: List[Dict[str, Any]]
    baseline_metrics: Dict[str, Any]
    report_markdown: str


@dataclass
class PostprocessingResult:
    """Strongly-typed result returned from the PostprocessingService."""
    features: List[Dict[str, Any]]
    cleaned_mask: Optional[np.ndarray] = None
    skeleton: Optional[np.ndarray] = None

@dataclass
class PipelineResult:
    """Strongly-typed final output of the entire E2E orchestration pipeline."""
    road_mask: Optional[np.ndarray] = None
    postprocessing: Optional[PostprocessingResult] = None
    graph: Optional[nx.MultiDiGraph] = None
    analysis_report: Optional[AnalysisResult] = None
    execution_metadata: Dict[str, Any] = field(default_factory=dict)
    status: str = "pending"
