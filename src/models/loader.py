"""
src/models/loader.py
====================
Phase B: Unified Loader

Restores the model regardless of its serialization format.
"""

import os
import io
import zipfile
import logging
import torch
from pathlib import Path
from collections import OrderedDict

from src.models.segformer import RoadSegFormer
from src.models.exceptions import CheckpointNotFoundError, InvalidCheckpointFormatError
from src.models.inspector import inspect_checkpoint

log = logging.getLogger("models.loader")

def _read_checkpoint_payload(checkpoint_path: Path) -> dict:
    if not checkpoint_path.exists():
        raise CheckpointNotFoundError(f"Checkpoint not found at {checkpoint_path}")

    if checkpoint_path.is_dir():
        # Handle unzipped PyTorch checkpoint
        if (checkpoint_path / "data.pkl").exists():
            log.info("Loading Unzipped PyTorch directory via in-memory zip.")
            b = io.BytesIO()
            with zipfile.ZipFile(b, 'w', zipfile.ZIP_STORED) as z:
                for root, _, files in os.walk(checkpoint_path):
                    for f in files:
                        file_path = os.path.join(root, f)
                        arcname = "archive/" + os.path.relpath(file_path, checkpoint_path)
                        arcname = arcname.replace('\\', '/')
                        z.write(file_path, arcname)
            b.seek(0)
            return torch.load(b, map_location="cpu")
        else:
            raise InvalidCheckpointFormatError("Directory is not a recognized unzipped checkpoint format.")
    else:
        # Standard file
        return torch.load(checkpoint_path, map_location="cpu")


def load_model(checkpoint_path: Path) -> RoadSegFormer:
    """
    Unified loader.
    Restores the RoadSegFormer model exactly.
    """
    log.info(f"Unified loader invoked for: {checkpoint_path}")
    
    payload = _read_checkpoint_payload(checkpoint_path)
    
    # Resolve the state dict
    if isinstance(payload, dict):
        if "model_state_dict" in payload:
            state_dict = payload["model_state_dict"]
        elif "state_dict" in payload:
            state_dict = payload["state_dict"]
        else:
            state_dict = payload
    else:
        raise InvalidCheckpointFormatError(f"Unexpected payload type: {type(payload)}")

    # Handle prefixed keys if they were saved directly from the wrapper
    # The saved keys might be `model.segformer...` while SegformerForSemanticSegmentation expects `segformer...`
    # However, since we initialize `RoadSegFormer.for_training()`, its `state_dict()` naturally expects `model.segformer...`
    
    # Determine num_classes dynamically from the classifier bias shape
    # SegFormer decode_head.classifier is a Conv2d mapping feature dimensions to num_classes
    num_classes = 2 # default
    bias_key = "model.decode_head.classifier.bias" if "model.decode_head.classifier.bias" in state_dict else "decode_head.classifier.bias"
    if bias_key in state_dict:
        num_classes = state_dict[bias_key].shape[0]
        log.info(f"Dynamically inferred num_classes={num_classes} from checkpoint.")
    
    # Initialize model dynamically
    from src.config.constants import MODEL_NAME, MODEL_ID2LABEL, MODEL_LABEL2ID
    from transformers import SegformerConfig, SegformerForSemanticSegmentation
    from src.config.settings import settings

    if num_classes == 1:
        # Override config for 1-class setup
        config = SegformerConfig.from_pretrained(
            MODEL_NAME,
            num_labels=1,
            id2label={0: "road"},
            label2id={"road": 0},
            cache_dir=str(settings.hf_cache_dir),
        )
    else:
        config = SegformerConfig.from_pretrained(
            MODEL_NAME,
            num_labels=num_classes,
            id2label=MODEL_ID2LABEL,
            label2id=MODEL_LABEL2ID,
            cache_dir=str(settings.hf_cache_dir),
        )
        
    hf_model = SegformerForSemanticSegmentation.from_pretrained(
        MODEL_NAME,
        config=config,
        ignore_mismatched_sizes=True,
        cache_dir=str(settings.hf_cache_dir),
    )
    instance = RoadSegFormer(hf_model)
    
    # Handle prefixed keys if they were saved directly from the wrapper
    sample_key = next(iter(state_dict.keys()))
    if not sample_key.startswith("model."):
        # If it doesn't have the wrapper prefix, we prefix it so it matches RoadSegFormer's internal state dict structure
        state_dict = {f"model.{k}": v for k, v in state_dict.items()}

    # Check for older SegFormer keys (stages vs encoder) and remap them to current HuggingFace format
    mapped_dict = {}
    for k, v in state_dict.items():
        # Map decode_head linear projections
        k = k.replace("decode_head.linear_projections.", "decode_head.linear_c.")
        
        if "segformer.stages." in k:
            # Map stages.X to encoder
            for i in range(4):
                k = k.replace(f"segformer.stages.{i}.layer_norm", f"segformer.encoder.layer_norm.{i}")
                k = k.replace(f"segformer.stages.{i}.patch_embeddings", f"segformer.encoder.patch_embeddings.{i}")
                
                # Map blocks: stages.X.blocks.Y -> encoder.block.X.Y
                for j in range(10): # Max blocks in a stage
                    if f"stages.{i}.blocks.{j}." in k:
                        k = k.replace(f"stages.{i}.blocks.{j}.", f"encoder.block.{i}.{j}.")
            
            # Map internal block layers
            k = k.replace(".layernorm_before", ".layer_norm_1")
            k = k.replace(".layernorm_after", ".layer_norm_2")
            k = k.replace(".attention.q_proj", ".attention.self.query")
            k = k.replace(".attention.k_proj", ".attention.self.key")
            k = k.replace(".attention.v_proj", ".attention.self.value")
            k = k.replace(".attention.o_proj", ".attention.output.dense")
            k = k.replace(".attention.sequence_reduction.sequence_reduction", ".attention.self.sr")
            k = k.replace(".attention.sequence_reduction.layer_norm", ".attention.self.layer_norm")
            k = k.replace(".mlp.fc1", ".mlp.dense1")
            k = k.replace(".mlp.fc2", ".mlp.dense2")
            
        mapped_dict[k] = v
        
    state_dict = mapped_dict

    instance.load_state_dict(state_dict)
        
    log.info("Model weights injected successfully.")
    
    return instance
