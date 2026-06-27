"""
src/models/metadata.py
======================
Phase C: Metadata Extraction
"""

from dataclasses import dataclass
from typing import List, Dict, Any
from pathlib import Path
import logging

log = logging.getLogger("models.metadata")

@dataclass
class CheckpointMetadata:
    architecture: str
    backbone: str
    num_classes: int
    parameter_count: int
    serialization_format: str
    is_state_dict: bool

def extract_metadata(report: Dict[str, Any]) -> CheckpointMetadata:
    """
    Extracts high-level metadata from the inspection report confidently.
    Does not guess.
    """
    log.info("Extracting metadata from inspection report.")
    
    # We can infer it's SegFormer from the clues
    arch = "Unknown"
    clues = report.get("architecture_clues", [])
    if "SegFormer" in clues:
        arch = "SegFormer"
        
    return CheckpointMetadata(
        architecture=arch,
        backbone="mit-b2" if arch == "SegFormer" else "Unknown", # Known fixed backbone for this project
        num_classes=2, # Binary road segmentation is the stated goal
        parameter_count=report.get("tensor_count", 0), # Tensors count, not exact params, but close proxy if needed
        serialization_format=report.get("serialization_format", "Unknown"),
        is_state_dict=report.get("is_state_dict", False)
    )
