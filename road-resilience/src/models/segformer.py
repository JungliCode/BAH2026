"""
src/models/segformer.py
========================
HuggingFace SegFormer-B2 wrapper for binary road segmentation.

Architecture:
  • nvidia/mit-b2 backbone (Mix Transformer — 25M params)
  • SegFormerDecodeHead → 2-class semantic segmentation head
  • Phase 1: pretrain on DeepGlobe (global, high-quality road labels)
  • Phase 2: fine-tune on India-specific data (Resourcesat, Cartosat, Bhuvan)

Usage:
    model = RoadSegFormer.from_pretrained()          # load latest checkpoint
    model = RoadSegFormer.for_training()             # initialise fresh
    logits = model(pixel_values)                     # (B, 2, H/4, W/4)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn
from transformers import (
    SegformerConfig,
    SegformerForSemanticSegmentation,
    SegformerImageProcessor,
)

from src.config.constants import (
    MODEL_ID2LABEL,
    MODEL_LABEL2ID,
    MODEL_NAME,
    MODEL_NUM_LABELS,
    TILE_SIZE,
)
from src.config.paths import PATHS
from src.config.settings import settings
from src.utils.logger import get_logger

log = get_logger(__name__, component="segformer")


class RoadSegFormer(nn.Module):
    """
    Thin wrapper around HuggingFace SegFormerForSemanticSegmentation.

    Why this wrapper?
    - Adds `.predict_mask()` convenience method that handles resizing logits back
      to original tile resolution (SegFormer outputs at 1/4 resolution).
    - Adds `.save()` / `.from_pretrained()` for checkpoint management.
    - Keeps HuggingFace model API hidden from trainer and predictor.
    """

    def __init__(self, hf_model: SegformerForSemanticSegmentation) -> None:
        super().__init__()
        self.model = hf_model
        self.device = torch.device(settings.device)
        self.model.to(self.device)

    # ── Factory Methods ───────────────────────────────────────────────────────

    @classmethod
    def for_training(cls, pretrained_backbone: str = MODEL_NAME) -> "RoadSegFormer":
        """
        Initialise a fresh model with the SegFormer-B2 backbone
        and a 2-class semantic segmentation head.
        """
        log.info("initialising_model", backbone=pretrained_backbone, num_labels=MODEL_NUM_LABELS)

        config = SegformerConfig.from_pretrained(
            pretrained_backbone,
            num_labels=MODEL_NUM_LABELS,
            id2label=MODEL_ID2LABEL,
            label2id=MODEL_LABEL2ID,
            cache_dir=str(settings.hf_cache_dir),
        )
        hf_model = SegformerForSemanticSegmentation.from_pretrained(
            pretrained_backbone,
            config=config,
            ignore_mismatched_sizes=True,
            cache_dir=str(settings.hf_cache_dir),
        )
        log.info("model_ready", params_M=sum(p.numel() for p in hf_model.parameters()) / 1e6)
        return cls(hf_model)

    @classmethod
    def from_checkpoint(cls, checkpoint_path: Path) -> "RoadSegFormer":
        """Load a saved checkpoint (.pt file containing full model state_dict)."""
        log.info("loading_checkpoint", path=str(checkpoint_path))
        checkpoint = torch.load(checkpoint_path, map_location="cpu")

        instance = cls.for_training()
        instance.model.load_state_dict(checkpoint["model_state_dict"])
        log.info(
            "checkpoint_loaded",
            epoch=checkpoint.get("epoch", "?"),
            val_iou=checkpoint.get("val_iou", "?"),
        )
        return instance

    @classmethod
    def from_latest(cls) -> "RoadSegFormer":
        """Load the latest available checkpoint (india_finetune > deepglobe_pretrain > fresh)."""
        if PATHS.checkpoints.india_finetune.exists():
            return cls.from_checkpoint(PATHS.checkpoints.india_finetune)
        if PATHS.checkpoints.deepglobe_pretrain.exists():
            return cls.from_checkpoint(PATHS.checkpoints.deepglobe_pretrain)
        log.warning("no_checkpoint_found_starting_fresh")
        return cls.for_training()

    # ── Forward Pass ──────────────────────────────────────────────────────────

    def forward(self, pixel_values: torch.Tensor) -> torch.Tensor:
        """
        Forward pass. Returns raw logits at 1/4 of input resolution.
        Shape: (B, num_labels, H//4, W//4)
        """
        pixel_values = pixel_values.to(self.device)
        outputs = self.model(pixel_values=pixel_values)
        return outputs.logits   # (B, 2, H//4, W//4)

    def predict_mask(
        self,
        pixel_values: torch.Tensor,
        threshold: float = 0.5,
    ) -> torch.Tensor:
        """
        Full-resolution binary road mask prediction.
        Returns uint8 tensor of shape (B, H, W) with values 0 or 1.
        """
        self.eval()
        with torch.no_grad():
            logits = self(pixel_values)               # (B, 2, H//4, W//4)
            # Upsample to input resolution
            upsampled = nn.functional.interpolate(
                logits,
                size=pixel_values.shape[-2:],         # (H, W)
                mode="bilinear",
                align_corners=False,
            )
            probs = torch.softmax(upsampled, dim=1)   # (B, 2, H, W)
            road_probs = probs[:, 1, :, :]            # (B, H, W)
            binary = (road_probs > threshold).to(torch.uint8)
        return binary

    # ── Checkpointing ─────────────────────────────────────────────────────────

    def save(
        self,
        path: Path,
        epoch: int,
        val_iou: float,
        optimizer_state: Optional[dict] = None,
    ) -> None:
        """Save model checkpoint with training metadata."""
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "model_state_dict": self.model.state_dict(),
            "epoch": epoch,
            "val_iou": val_iou,
        }
        if optimizer_state:
            payload["optimizer_state_dict"] = optimizer_state
        torch.save(payload, path)
        log.info("checkpoint_saved", path=str(path), epoch=epoch, val_iou=f"{val_iou:.4f}")

    # ── Image Processor ───────────────────────────────────────────────────────

    @staticmethod
    def get_processor() -> SegformerImageProcessor:
        """Return the image processor for pre-processing input images."""
        return SegformerImageProcessor.from_pretrained(
            MODEL_NAME,
            do_resize=False,     # we handle tiling ourselves
            do_normalize=True,
            cache_dir=str(settings.hf_cache_dir),
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def parameter_count(self) -> dict[str, int]:
        total = sum(p.numel() for p in self.parameters())
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        return {"total": total, "trainable": trainable}

    def freeze_backbone(self) -> None:
        """Freeze encoder weights — only train the decode head (phase 2 fine-tuning)."""
        for name, param in self.model.named_parameters():
            if "decode_head" not in name:
                param.requires_grad = False
        log.info("backbone_frozen", trainable=self.parameter_count()["trainable"])

    def unfreeze_all(self) -> None:
        """Unfreeze all weights for full fine-tuning."""
        for param in self.parameters():
            param.requires_grad = True
        log.info("all_weights_unfrozen")
