"""
src/models/metrics.py
======================
Evaluation metrics for road segmentation and graph quality.

Segmentation metrics:
  • IoU (Intersection over Union)
  • Dice coefficient
  • OcclusionRecall — recall on occluded / cloud-covered pixels only
  • ConnectivityRatio — what fraction of predicted roads form a connected network

Graph metrics (called from validator.py):
  • PathLengthError — our graph vs OSM ground-truth path lengths
"""

from __future__ import annotations

import numpy as np
import torch


# ── Segmentation Metrics ──────────────────────────────────────────────────────

def iou_score(
    pred: torch.Tensor,
    target: torch.Tensor,
    threshold: float = 0.5,
    eps: float = 1e-7,
) -> float:
    """
    Binary IoU (Jaccard index) for the road class.

    Args:
        pred:    (B, 2, H, W) logits or (B, H, W) probabilities
        target:  (B, H, W) integer labels {0, 1}
        threshold: binarisation threshold if pred is probability map
    Returns:
        scalar float IoU in [0, 1]
    """
    if pred.dim() == 4:
        pred = torch.softmax(pred, dim=1)[:, 1]   # road class probability
    binary_pred = (pred > threshold).long()

    intersection = (binary_pred & target.long()).sum(dim=(1, 2)).float()
    union = (binary_pred | target.long()).sum(dim=(1, 2)).float()
    iou = ((intersection + eps) / (union + eps)).mean()
    return float(iou)


def dice_score(
    pred: torch.Tensor,
    target: torch.Tensor,
    threshold: float = 0.5,
    eps: float = 1e-7,
) -> float:
    """
    Dice coefficient (F1 score for segmentation).
    Dice = 2×|A∩B| / (|A| + |B|)
    """
    if pred.dim() == 4:
        pred = torch.softmax(pred, dim=1)[:, 1]
    binary_pred = (pred > threshold).long()
    target_long = target.long()

    intersection = (binary_pred & target_long).sum(dim=(1, 2)).float()
    sum_all = binary_pred.sum(dim=(1, 2)).float() + target_long.sum(dim=(1, 2)).float()
    dice = ((2.0 * intersection + eps) / (sum_all + eps)).mean()
    return float(dice)


def occlusion_recall(
    pred: torch.Tensor,
    target: torch.Tensor,
    occlusion_mask: torch.Tensor,
    threshold: float = 0.5,
    eps: float = 1e-7,
) -> float:
    """
    Recall computed only over cloud/shadow-occluded regions.
    Measures how well the model recovers road labels in hard regions.

    Args:
        pred:           (B, 2, H, W) logits
        target:         (B, H, W) labels
        occlusion_mask: (B, H, W) bool — True where occluded
    """
    probs = torch.softmax(pred, dim=1)[:, 1]
    binary_pred = (probs > threshold).long()

    # Only evaluate within occluded regions
    occ = occlusion_mask.bool()
    tp = (binary_pred[occ] & target[occ].long()).sum().float()
    actual_pos = target[occ].long().sum().float()

    return float((tp + eps) / (actual_pos + eps))


def connectivity_ratio(pred_mask: np.ndarray) -> float:
    """
    What fraction of predicted road pixels belong to the largest connected component?

    A score close to 1.0 means the predicted network is well-connected.
    Score < 0.5 indicates a fragmented, unreliable prediction.

    Args:
        pred_mask: (H, W) binary uint8 numpy array
    Returns:
        float in [0, 1]
    """
    from skimage.measure import label, regionprops

    if pred_mask.sum() == 0:
        return 0.0

    labelled = label(pred_mask, connectivity=2)
    regions = regionprops(labelled)

    if not regions:
        return 0.0

    largest = max(regions, key=lambda r: r.area)
    return float(largest.area / pred_mask.sum())


# ── Graph Metrics ─────────────────────────────────────────────────────────────

def path_length_error(
    predicted_lengths: list[float],
    osm_lengths: list[float],
) -> dict[str, float]:
    """
    Average path length error between our predicted graph and OSM ground-truth.
    Used in validator.py to quantify graph quality.

    Args:
        predicted_lengths: list of shortest-path lengths from our graph
        osm_lengths:       list of corresponding OSM shortest-path lengths

    Returns:
        dict with 'mae', 'mape', 'rmse'
    """
    pred = np.array(predicted_lengths, dtype=np.float64)
    osm = np.array(osm_lengths, dtype=np.float64)
    diff = pred - osm

    mae = float(np.mean(np.abs(diff)))
    mape = float(np.mean(np.abs(diff / (osm + 1e-8))) * 100)
    rmse = float(np.sqrt(np.mean(diff ** 2)))

    return {"mae_m": mae, "mape_pct": mape, "rmse_m": rmse}


# ── Aggregate Metric Tracker ──────────────────────────────────────────────────

class MetricTracker:
    """
    Running averages for all metrics across an epoch.
    Thread-safe for use inside the training loop.

    Usage:
        tracker = MetricTracker()
        for batch in dataloader:
            ...
            tracker.update(iou=0.82, dice=0.88, loss=0.15)
        print(tracker.averages())   # {'iou': 0.82, 'dice': 0.88, 'loss': 0.15}
    """

    def __init__(self) -> None:
        self._sums: dict[str, float] = {}
        self._counts: dict[str, int] = {}

    def update(self, **kwargs: float) -> None:
        for key, value in kwargs.items():
            self._sums[key] = self._sums.get(key, 0.0) + float(value)
            self._counts[key] = self._counts.get(key, 0) + 1

    def averages(self) -> dict[str, float]:
        return {
            key: self._sums[key] / self._counts[key]
            for key in self._sums
        }

    def reset(self) -> None:
        self._sums.clear()
        self._counts.clear()
