"""
src/models/trainer.py
======================
Training loop for RoadSegFormer — two-phase training strategy.

Phase 1 — DeepGlobe pretrain:
  • Full backbone + head training
  • Higher LR (6e-5), CosineAnnealing
  • 30 epochs, batch=8

Phase 2 — India fine-tune:
  • Backbone optionally frozen for first 5 epochs
  • Lower LR (2e-5), warmup + cosine decay
  • 20 epochs, batch=4

Features:
  • Early stopping with patience
  • Checkpoint on best val IoU
  • Training history saved to JSON
  • TensorBoard-compatible metric logging via structlog
  • Gradient clipping
  • AMP (Automatic Mixed Precision) when CUDA available
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
from torch.utils.data import DataLoader

from src.config.constants import (
    PHASE1_BATCH_SIZE,
    PHASE1_EPOCHS,
    PHASE1_LR,
    PHASE2_BATCH_SIZE,
    PHASE2_EPOCHS,
    PHASE2_LR,
)
from src.config.paths import PATHS
from src.models.losses import CombinedLoss
from src.models.metrics import MetricTracker, dice_score, iou_score
from src.models.segformer import RoadSegFormer
from src.utils.logger import get_logger

log = get_logger(__name__, component="trainer")


class EarlyStopping:
    """Stops training when val metric stops improving."""

    def __init__(self, patience: int = 7, min_delta: float = 1e-4) -> None:
        self.patience = patience
        self.min_delta = min_delta
        self.best: float = -float("inf")
        self.counter: int = 0
        self.should_stop: bool = False

    def step(self, val_metric: float) -> None:
        if val_metric > self.best + self.min_delta:
            self.best = val_metric
            self.counter = 0
        else:
            self.counter += 1
            log.info("early_stopping_counter", counter=self.counter, patience=self.patience)
            if self.counter >= self.patience:
                self.should_stop = True
                log.info("early_stopping_triggered")


class Trainer:
    """
    Orchestrates both training phases for RoadSegFormer.

    Usage:
        model = RoadSegFormer.for_training()
        trainer = Trainer(model, train_loader, val_loader)
        trainer.run_phase1()   # pretrain on DeepGlobe
        trainer.run_phase2()   # fine-tune on India data
    """

    def __init__(
        self,
        model: RoadSegFormer,
        train_loader: DataLoader,
        val_loader: DataLoader,
        device: Optional[torch.device] = None,
    ) -> None:
        self.model = model
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model.model.to(self.device)

        self.scaler = torch.cuda.amp.GradScaler(enabled=self.device.type == "cuda")
        self.history: list[dict] = []

    # ── Phase 1 ───────────────────────────────────────────────────────────────

    def run_phase1(self) -> None:
        """Pretrain on DeepGlobe with full model update."""
        log.info("starting_phase1", epochs=PHASE1_EPOCHS, lr=PHASE1_LR)
        self.model.unfreeze_all()

        optimizer = AdamW(self.model.parameters(), lr=PHASE1_LR, weight_decay=1e-4)
        scheduler = CosineAnnealingLR(optimizer, T_max=PHASE1_EPOCHS, eta_min=1e-6)
        early_stop = EarlyStopping(patience=8)

        self._train_loop(
            epochs=PHASE1_EPOCHS,
            optimizer=optimizer,
            scheduler=scheduler,
            early_stop=early_stop,
            checkpoint_path=PATHS.checkpoints.deepglobe_pretrain,
            phase="phase1",
        )

    # ── Phase 2 ───────────────────────────────────────────────────────────────

    def run_phase2(self) -> None:
        """Fine-tune on India-specific data with lower LR."""
        log.info("starting_phase2", epochs=PHASE2_EPOCHS, lr=PHASE2_LR)

        optimizer = AdamW(
            filter(lambda p: p.requires_grad, self.model.parameters()),
            lr=PHASE2_LR,
            weight_decay=1e-4,
        )
        scheduler = CosineAnnealingLR(optimizer, T_max=PHASE2_EPOCHS, eta_min=1e-7)
        early_stop = EarlyStopping(patience=5)

        self._train_loop(
            epochs=PHASE2_EPOCHS,
            optimizer=optimizer,
            scheduler=scheduler,
            early_stop=early_stop,
            checkpoint_path=PATHS.checkpoints.india_finetune,
            phase="phase2",
        )

    # ── Core Loop ─────────────────────────────────────────────────────────────

    def _train_loop(
        self,
        epochs: int,
        optimizer: torch.optim.Optimizer,
        scheduler: torch.optim.lr_scheduler._LRScheduler,
        early_stop: EarlyStopping,
        checkpoint_path: Path,
        phase: str,
    ) -> None:
        loss_fn = CombinedLoss()
        best_val_iou = -float("inf")

        for epoch in range(1, epochs + 1):
            t0 = time.time()

            # Train
            train_metrics = self._train_epoch(optimizer, loss_fn)

            # Validate
            val_metrics = self._val_epoch(loss_fn)
            scheduler.step()

            elapsed = time.time() - t0
            log.info(
                "epoch_complete",
                phase=phase,
                epoch=epoch,
                epochs=epochs,
                **train_metrics,
                **{f"val_{k}": v for k, v in val_metrics.items()},
                elapsed_s=round(elapsed, 1),
                lr=scheduler.get_last_lr()[0],
            )

            # Record history
            self.history.append(
                {"phase": phase, "epoch": epoch, **train_metrics, **val_metrics}
            )
            self._save_history()

            # Checkpoint on best val IoU
            val_iou = val_metrics.get("iou", 0.0)
            if val_iou > best_val_iou:
                best_val_iou = val_iou
                self.model.save(checkpoint_path, epoch=epoch, val_iou=val_iou)

            # Early stopping
            early_stop.step(val_iou)
            if early_stop.should_stop:
                log.info("training_stopped_early", phase=phase, epoch=epoch)
                break

    def _train_epoch(
        self,
        optimizer: torch.optim.Optimizer,
        loss_fn: nn.Module,
    ) -> dict[str, float]:
        self.model.train()
        tracker = MetricTracker()

        for batch in self.train_loader:
            images, masks = batch["image"].to(self.device), batch["mask"].to(self.device)

            optimizer.zero_grad()
            with torch.cuda.amp.autocast(enabled=self.device.type == "cuda"):
                logits = self.model(images)
                # Upsample logits to match mask size for loss
                logits_up = nn.functional.interpolate(
                    logits, size=masks.shape[-2:], mode="bilinear", align_corners=False
                )
                loss = loss_fn(logits_up, masks)

            self.scaler.scale(loss).backward()
            self.scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.scaler.step(optimizer)
            self.scaler.update()

            tracker.update(
                loss=loss.item(),
                iou=iou_score(logits_up.detach(), masks),
                dice=dice_score(logits_up.detach(), masks),
            )

        return tracker.averages()

    @torch.no_grad()
    def _val_epoch(self, loss_fn: nn.Module) -> dict[str, float]:
        self.model.eval()
        tracker = MetricTracker()

        for batch in self.val_loader:
            images, masks = batch["image"].to(self.device), batch["mask"].to(self.device)
            logits = self.model(images)
            logits_up = nn.functional.interpolate(
                logits, size=masks.shape[-2:], mode="bilinear", align_corners=False
            )
            loss = loss_fn(logits_up, masks)
            tracker.update(
                loss=loss.item(),
                iou=iou_score(logits_up, masks),
                dice=dice_score(logits_up, masks),
            )

        return tracker.averages()

    def _save_history(self) -> None:
        with open(PATHS.checkpoints.training_history, "w") as f:
            json.dump(self.history, f, indent=2)
