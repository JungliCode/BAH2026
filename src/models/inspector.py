"""
src/models/inspector.py
=======================
Phase A: Checkpoint Inspection

Examines checkpoints without modifying them to identify serialization formats,
returned object types, keys, and tensor counts.
"""

import os
import io
import zipfile
import logging
from pathlib import Path
from typing import Dict, Any
import torch

from src.models.exceptions import CheckpointNotFoundError

log = logging.getLogger("models.inspector")

def inspect_checkpoint(checkpoint_path: Path) -> Dict[str, Any]:
    """
    Inspects a given checkpoint path without modifying it.
    Attempts to read it into memory and parse it with torch.load.
    """
    if not checkpoint_path.exists():
        raise CheckpointNotFoundError(f"Checkpoint not found at {checkpoint_path}")

    log.info(f"Starting inspection of: {checkpoint_path}")
    report = {
        "path": str(checkpoint_path),
        "is_dir": checkpoint_path.is_dir(),
        "serialization_format": "Unknown",
        "object_type": "Unknown",
        "top_level_keys": [],
        "tensor_count": 0,
        "is_state_dict": False,
        "is_full_module": False,
        "architecture_clues": [],
    }

    try:
        # Determine format and read bytes
        if checkpoint_path.is_dir():
            # Check for HuggingFace
            if (checkpoint_path / "config.json").exists():
                report["serialization_format"] = "HuggingFace Directory"
                log.info("Detected HuggingFace directory structure.")
                return report
            elif (checkpoint_path / "data.pkl").exists():
                report["serialization_format"] = "Unzipped PyTorch Checkpoint Directory"
                log.info("Detected Unzipped PyTorch directory. Creating in-memory zip.")
                
                b = io.BytesIO()
                with zipfile.ZipFile(b, 'w', zipfile.ZIP_STORED) as z:
                    for root, _, files in os.walk(checkpoint_path):
                        for f in files:
                            file_path = os.path.join(root, f)
                            arcname = "archive/" + os.path.relpath(file_path, checkpoint_path)
                            # Convert windows backslashes to forward slashes for the archive
                            arcname = arcname.replace('\\', '/')
                            z.write(file_path, arcname)
                b.seek(0)
                payload = torch.load(b, map_location="cpu")
            else:
                report["serialization_format"] = "Unknown Directory Structure"
                return report
        else:
            report["serialization_format"] = "Standard File"
            payload = torch.load(checkpoint_path, map_location="cpu")

        report["object_type"] = type(payload).__name__
        
        # Analyze the payload
        if isinstance(payload, dict):
            report["top_level_keys"] = list(payload.keys())
            
            # Check if it's a raw state dict or a training checkpoint wrapper
            if "model_state_dict" in payload or "state_dict" in payload:
                report["is_state_dict"] = False
                report["serialization_format"] += " (Training Wrapper Dict)"
                # Look into the model dict for tensor count
                state_dict = payload.get("model_state_dict", payload.get("state_dict"))
                if isinstance(state_dict, dict):
                    report["tensor_count"] = sum(1 for v in state_dict.values() if isinstance(v, torch.Tensor))
                    report["architecture_clues"] = _get_architecture_clues(state_dict)
            else:
                # Might be a raw state_dict
                tensors = sum(1 for v in payload.values() if isinstance(v, torch.Tensor))
                if tensors > 0:
                    report["is_state_dict"] = True
                    report["tensor_count"] = tensors
                    report["architecture_clues"] = _get_architecture_clues(payload)
                
        elif isinstance(payload, torch.nn.Module):
            report["is_full_module"] = True
            report["tensor_count"] = sum(1 for _ in payload.parameters())
            report["architecture_clues"] = [type(payload).__name__]
            
        log.info(f"Inspection complete: Object type {report['object_type']}, Tensors: {report['tensor_count']}")

    except Exception as e:
        log.error(f"Failed to inspect checkpoint {checkpoint_path}: {e}")
        report["error"] = str(e)

    return report

def _get_architecture_clues(state_dict: Dict[str, Any]) -> list:
    clues = set()
    for key in state_dict.keys():
        if "segformer" in key.lower():
            clues.add("SegFormer")
        if "encoder" in key.lower():
            clues.add("Encoder")
        if "decode_head" in key.lower():
            clues.add("DecodeHead")
        if "resnet" in key.lower():
            clues.add("ResNet")
    return list(clues)
