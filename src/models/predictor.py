"""
src/models/predictor.py
=======================
Inference utilities for RoadSegFormer:
  • Batch tensor probability / binary mask prediction
  • Hann-blended overlapping sliding-window tiled inference for large imagery
  • Optional flip Test-Time Augmentation (TTA)
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

from src.config.constants import TILE_OVERLAP, TILE_SIZE
from src.models.segformer import RoadSegFormer

_IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
_IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)


def _make_hann_window(height: int, width: int) -> np.ndarray:
    """2D cosine/Hann blending window clipped away from zero at boundaries."""
    wy = np.hanning(height) if height > 2 else np.ones(height)
    wx = np.hanning(width) if width > 2 else np.ones(width)
    win = np.outer(wy, wx).astype(np.float32)
    return np.clip(win, 0.05, 1.0)


def _tile_starts(total: int, tile: int, stride: int) -> list[int]:
    if total <= tile:
        return [0]
    starts = list(range(0, total - tile + 1, stride))
    if starts[-1] != total - tile:
        starts.append(total - tile)
    return starts


class RoadNetworkPredictor:
    """
    Handles inference logic for the RoadSegFormer model, ensuring compatibility
    across differently trained architectures (e.g. 1-class vs 2-class outputs).
    """

    def __init__(self, model: RoadSegFormer) -> None:
        self.model = model

    def predict_proba(self, pixel_values: torch.Tensor) -> torch.Tensor:
        """
        Full-resolution continuous road probability prediction.
        Returns float32 tensor of shape (B, H, W) with values in [0, 1].
        """
        self.model.eval()
        with torch.no_grad():
            logits = self.model(pixel_values)
            upsampled = nn.functional.interpolate(
                logits,
                size=pixel_values.shape[-2:],
                mode="bilinear",
                align_corners=False,
            )
            num_classes = upsampled.shape[1]
            if num_classes == 1:
                return torch.sigmoid(upsampled)[:, 0, :, :]
            return torch.softmax(upsampled, dim=1)[:, 1, :, :]

    def predict_mask(
        self,
        pixel_values: torch.Tensor,
        threshold: float = 0.5,
    ) -> torch.Tensor:
        """
        Full-resolution binary road mask prediction.
        Returns uint8 tensor of shape (B, H, W) with values 0 or 1.
        """
        road_probs = self.predict_proba(pixel_values)
        return (road_probs > threshold).to(torch.uint8)

    def predict_proba_tiled(
        self,
        image_rgb: np.ndarray,
        tile_size: int = TILE_SIZE,
        overlap: int = TILE_OVERLAP,
        tta: bool = False,
    ) -> np.ndarray:
        """
        Run sliding-window inference with Hann window blending so large images
        retain full spatial detail without tile boundary seams.
        """
        if image_rgb.ndim != 3:
            raise ValueError(f"Expected 3D RGB image array, got {image_rgb.ndim}D")

        h, w, _ = image_rgb.shape
        device = self.model.device

        def _run_patch(patch_rgb: np.ndarray) -> np.ndarray:
            arr = np.transpose(patch_rgb, (2, 0, 1)).astype(np.float32) / 255.0
            arr = (arr - _IMAGENET_MEAN) / _IMAGENET_STD
            tensor = torch.from_numpy(arr).unsqueeze(0).to(device)
            prob = self.predict_proba(tensor).squeeze(0).cpu().numpy()
            if tta:
                tensor_flip = torch.flip(tensor, dims=[3])
                prob_flip = torch.flip(
                    self.predict_proba(tensor_flip), dims=[2]
                ).squeeze(0).cpu().numpy()
                prob = 0.5 * (prob + prob_flip)
            return prob

        if h <= tile_size and w <= tile_size:
            return _run_patch(image_rgb).astype(np.float32)

        stride = max(tile_size - overlap, 1)
        y_starts = _tile_starts(h, tile_size, stride)
        x_starts = _tile_starts(w, tile_size, stride)

        accum = np.zeros((h, w), dtype=np.float32)
        weights = np.zeros((h, w), dtype=np.float32)

        for y0 in y_starts:
            y1 = min(y0 + tile_size, h)
            for x0 in x_starts:
                x1 = min(x0 + tile_size, w)
                patch = image_rgb[y0:y1, x0:x1]
                win = _make_hann_window(y1 - y0, x1 - x0)
                prob = _run_patch(patch)
                accum[y0:y1, x0:x1] += prob * win
                weights[y0:y1, x0:x1] += win

        return (accum / np.maximum(weights, 1e-6)).astype(np.float32)
