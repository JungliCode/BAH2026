"""
src/models/losses.py
=====================
Custom loss functions for road segmentation.

Losses implemented:
  • DiceLoss           — handles class imbalance (roads are <10% of pixels)
  • BinaryFocalLoss    — down-weights easy negatives (background)
  • OcclusionWeightedLoss — higher penalty on monsoon-occluded or shadowed pixels
  • CombinedLoss       — Dice × 0.6 + BCE × 0.4 (configurable)

All losses work on logits (before softmax) for numerical stability.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from src.config.constants import BCE_LOSS_WEIGHT, DICE_LOSS_WEIGHT


class DiceLoss(nn.Module):
    """
    Soft Dice loss for binary segmentation.
    Handles extreme class imbalance — roads are typically 5-15% of pixels.

    Formula:
        Dice = 1 - (2 * |A ∩ B| + smooth) / (|A| + |B| + smooth)
    """

    def __init__(self, smooth: float = 1.0) -> None:
        super().__init__()
        self.smooth = smooth

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits:  (B, 2, H, W) — raw model output
            targets: (B, H, W)    — integer class labels {0, 1}
        """
        probs = torch.softmax(logits, dim=1)[:, 1]    # road class probability
        targets_f = targets.float()

        intersection = (probs * targets_f).sum(dim=(1, 2))
        union = probs.sum(dim=(1, 2)) + targets_f.sum(dim=(1, 2))
        dice = (2.0 * intersection + self.smooth) / (union + self.smooth)
        return 1.0 - dice.mean()


class BinaryFocalLoss(nn.Module):
    """
    Focal loss (Lin et al., 2017) for binary road segmentation.
    Reduces the relative loss for well-classified easy examples,
    putting more focus on hard, misclassified pixels (e.g. road under shadow).

    FL(p) = -α(1-p)^γ log(p)
    """

    def __init__(self, alpha: float = 0.25, gamma: float = 2.0) -> None:
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        probs = torch.softmax(logits, dim=1)[:, 1]
        targets_f = targets.float()

        bce = F.binary_cross_entropy(probs, targets_f, reduction="none")
        p_t = probs * targets_f + (1 - probs) * (1 - targets_f)
        focal_weight = self.alpha * (1 - p_t) ** self.gamma
        return (focal_weight * bce).mean()


class OcclusionWeightedLoss(nn.Module):
    """
    Occlusion-aware loss variant for monsoon cloud / shadow pixels.

    A weight map (same H×W as target) is passed in, with:
      • weight=1.0 for normal pixels
      • weight=WEIGHT_OCCLUDED (>1) for cloud/shadow-occluded regions
        where the model must rely on multi-temporal context

    The base loss (Dice + BCE) is multiplied elementwise by the weight map.
    """

    WEIGHT_OCCLUDED: float = 2.5

    def __init__(
        self,
        dice_weight: float = DICE_LOSS_WEIGHT,
        bce_weight: float = BCE_LOSS_WEIGHT,
    ) -> None:
        super().__init__()
        self.dice = DiceLoss()
        self.dice_w = dice_weight
        self.bce_w = bce_weight

    def forward(
        self,
        logits: torch.Tensor,
        targets: torch.Tensor,
        occlusion_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """
        Args:
            logits:         (B, 2, H, W)
            targets:        (B, H, W) integer labels
            occlusion_mask: (B, H, W) float weights — 1.0 = normal, >1 = occluded
        """
        dice_loss = self.dice(logits, targets)

        # Weighted BCE
        probs = torch.softmax(logits, dim=1)[:, 1]
        bce = F.binary_cross_entropy(probs, targets.float(), reduction="none")  # (B, H, W)

        if occlusion_mask is not None:
            bce = bce * occlusion_mask

        bce_loss = bce.mean()
        return self.dice_w * dice_loss + self.bce_w * bce_loss


class CombinedLoss(nn.Module):
    """
    Default production loss = Dice×0.6 + BCE×0.4.
    Swap to OcclusionWeightedLoss when weight maps are available.
    """

    def __init__(
        self,
        dice_weight: float = DICE_LOSS_WEIGHT,
        bce_weight: float = BCE_LOSS_WEIGHT,
    ) -> None:
        super().__init__()
        self.dice = DiceLoss()
        self.dice_w = dice_weight
        self.bce_w = bce_weight

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        dice_loss = self.dice(logits, targets)
        probs = torch.softmax(logits, dim=1)[:, 1]
        bce_loss = F.binary_cross_entropy(probs, targets.float())
        return self.dice_w * dice_loss + self.bce_w * bce_loss
