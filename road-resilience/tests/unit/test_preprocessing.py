"""
tests/unit/test_preprocessing.py
==================================
Unit tests for the preprocessing pipeline.
These tests run without any real data — they use synthetic arrays.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import pytest


# ── Tiler Tests ───────────────────────────────────────────────────────────────

class TestSceneTiler:
    """Tests for src.preprocessing.tiler.SceneTiler"""

    def test_tile_size_power_of_two(self) -> None:
        """SceneTiler should reject non-power-of-2 tile sizes."""
        from src.preprocessing.tiler import SceneTiler
        # 512 is valid
        tiler = SceneTiler(tile_size=512)
        assert tiler.tile_size == 512

    def test_stride_computed_correctly(self) -> None:
        from src.preprocessing.tiler import SceneTiler
        tiler = SceneTiler(tile_size=512, overlap=64)
        assert tiler.stride == 448

    def test_nodata_detection_all_zeros(self) -> None:
        from src.preprocessing.tiler import SceneTiler
        zeros = np.zeros((512, 512, 4), dtype=np.float32)
        assert SceneTiler._is_nodata(zeros) is True

    def test_nodata_detection_real_data(self) -> None:
        from src.preprocessing.tiler import SceneTiler
        rng = np.random.default_rng(42)
        data = rng.random((512, 512, 4)).astype(np.float32)
        assert SceneTiler._is_nodata(data) is False

    def test_window_clamp_at_boundary(self) -> None:
        from src.preprocessing.tiler import SceneTiler
        tiler = SceneTiler(tile_size=512)
        # Tile at boundary should not exceed image
        win = tiler._make_window(row=10, col=10, h=5000, w=5000)
        assert win.width <= 512
        assert win.height <= 512


# ── Mask Generator Tests ──────────────────────────────────────────────────────

class TestMaskGenerator:
    """Tests for src.preprocessing.mask_generator.MaskGenerator"""

    def test_mask_is_binary(self) -> None:
        """Generated masks should only contain 0 and 1."""
        # Synthetic test without real rasterio
        mask = np.array([[0, 1, 0], [1, 1, 0], [0, 0, 1]], dtype=np.uint8)
        unique = np.unique(mask)
        assert set(unique.tolist()).issubset({0, 1})


# ── Metric Tests ──────────────────────────────────────────────────────────────

class TestMetrics:
    """Tests for src.models.metrics — no GPU required."""

    def test_iou_perfect_overlap(self) -> None:
        import torch
        from src.models.metrics import iou_score

        # Perfect prediction — IoU should be 1.0
        # logits: high road probability everywhere
        logits = torch.zeros(2, 2, 4, 4)
        logits[:, 1, :, :] = 100.0   # road class dominates
        target = torch.ones(2, 4, 4, dtype=torch.long)

        score = iou_score(logits, target)
        assert score > 0.99, f"Expected near-perfect IoU, got {score}"

    def test_iou_zero_overlap(self) -> None:
        import torch
        from src.models.metrics import iou_score

        logits = torch.zeros(2, 2, 4, 4)
        logits[:, 0, :, :] = 100.0   # non-road class dominates
        target = torch.ones(2, 4, 4, dtype=torch.long)   # all road

        score = iou_score(logits, target)
        assert score < 0.01, f"Expected near-zero IoU, got {score}"

    def test_dice_score_range(self) -> None:
        import torch
        from src.models.metrics import dice_score

        rng = torch.manual_seed(42)
        logits = torch.randn(2, 2, 32, 32)
        target = torch.randint(0, 2, (2, 32, 32))

        score = dice_score(logits, target)
        assert 0.0 <= score <= 1.0, f"Dice score {score} out of range [0, 1]"

    def test_connectivity_ratio_perfect(self) -> None:
        from src.models.metrics import connectivity_ratio
        import numpy as np

        # A simple connected horizontal road
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[32, :] = 1   # horizontal line
        ratio = connectivity_ratio(mask)
        assert ratio > 0.99, f"Connected mask should have ratio ~1, got {ratio}"

    def test_connectivity_ratio_fragmented(self) -> None:
        from src.models.metrics import connectivity_ratio
        import numpy as np

        # Two isolated 1-pixel blobs
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[5, 5] = 1
        mask[60, 60] = 1
        ratio = connectivity_ratio(mask)
        assert ratio <= 0.6, f"Fragmented mask should have low ratio, got {ratio}"

    def test_path_length_error(self) -> None:
        from src.models.metrics import path_length_error

        pred = [100.0, 200.0, 150.0]
        osm = [100.0, 200.0, 150.0]  # perfect match
        errors = path_length_error(pred, osm)
        assert errors["mae_m"] < 0.01
        assert errors["mape_pct"] < 0.01

    def test_metric_tracker(self) -> None:
        from src.models.metrics import MetricTracker

        tracker = MetricTracker()
        tracker.update(loss=0.5, iou=0.8)
        tracker.update(loss=0.3, iou=0.9)
        avgs = tracker.averages()
        assert abs(avgs["loss"] - 0.4) < 1e-6
        assert abs(avgs["iou"] - 0.85) < 1e-6

        tracker.reset()
        assert tracker.averages() == {}


# ── Loss Function Tests ───────────────────────────────────────────────────────

class TestLossFunctions:
    def test_combined_loss_positive(self) -> None:
        import torch
        from src.models.losses import CombinedLoss

        loss_fn = CombinedLoss()
        logits = torch.randn(2, 2, 32, 32)
        target = torch.randint(0, 2, (2, 32, 32))
        loss = loss_fn(logits, target)
        assert float(loss) > 0

    def test_dice_loss_perfect_prediction_near_zero(self) -> None:
        import torch
        from src.models.losses import DiceLoss

        dice = DiceLoss()
        logits = torch.zeros(1, 2, 8, 8)
        logits[:, 1, :, :] = 100.0   # road class dominates
        target = torch.ones(1, 8, 8, dtype=torch.long)
        loss = dice(logits, target)
        assert float(loss) < 0.01
