"""
src/pipeline/stage_03_train.py
==============================
Phase 2 Training (Fine-Tuning on Sentinel-2 + OSM).
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset, random_split

from src.config.constants import PHASE2_BATCH_SIZE
from src.config.paths import PATHS
from src.models.segformer import RoadSegFormer
from src.models.trainer import Trainer
from src.utils.logger import get_logger

log = get_logger(__name__, component="stage_03_train")


class Sentinel2Dataset(Dataset):
    def __init__(self, tiles_dir: Path, masks_dir: Path):
        self.tiles_dir = tiles_dir
        self.masks_dir = masks_dir
        self.tile_files = sorted(list(self.tiles_dir.glob("*.npy")))
        
    def __len__(self) -> int:
        return len(self.tile_files)
        
    def __getitem__(self, idx: int) -> dict[str, torch.Tensor]:
        tile_path = self.tile_files[idx]
        tile_id = tile_path.stem
        mask_path = self.masks_dir / f"{tile_id}_mask.npy"
        
        # Load image (H, W, C) float32 in [0, 1]
        image = np.load(tile_path)
        # Convert to (C, H, W)
        image = image.transpose(2, 0, 1)
        
        # Load mask (H, W) uint8
        if mask_path.exists():
            mask = np.load(mask_path)
        else:
            mask = np.zeros(image.shape[1:], dtype=np.uint8)
            
        return {
            "image": torch.tensor(image, dtype=torch.float32),
            "mask": torch.tensor(mask, dtype=torch.long)
        }


def convert_phase1_legacy_checkpoint(ckpt_path: Path) -> RoadSegFormer:
    """
    Converts the Phase 1 Lightning 1-class BCE checkpoint into the 
    2-class CrossEntropy format expected by Phase 2.
    """
    log.info("converting_legacy_checkpoint", path=str(ckpt_path))
    
    # Load 1-class state dict
    state_dict = torch.load(ckpt_path, map_location="cpu")
    
    # Initialise new 2-class model
    model = RoadSegFormer.for_training()
    new_state_dict = model.state_dict()
    
    # Map weights
    adapted_keys = 0
    missing_keys = 0
    
    for key, new_tensor in new_state_dict.items():
        if key in state_dict:
            old_tensor = state_dict[key]
            
            # If it's the classifier layer (1 channel vs 2 channels)
            if old_tensor.shape != new_tensor.shape and "classifier" in key:
                log.info("adapting_classifier_shape", key=key, old=old_tensor.shape, new=new_tensor.shape)
                # old_tensor is (1, 768, 1, 1) or (1,)
                # We need (2, 768, 1, 1) or (2,)
                
                # Class 1 (Road) gets the original weights
                new_tensor.data[1].copy_(old_tensor.data[0])
                # Class 0 (Background) gets the negative weights (so softmax gives ~sigmoid)
                new_tensor.data[0].copy_(-old_tensor.data[0])
                
                adapted_keys += 1
            else:
                new_tensor.data.copy_(old_tensor.data)
                adapted_keys += 1
        else:
            missing_keys += 1
            
    log.info("checkpoint_adapted", adapted=adapted_keys, missing=missing_keys)
    return model


def run() -> dict:
    log.info("starting_phase2_training")
    
    dataset = Sentinel2Dataset(PATHS.processed.tiles_dir, PATHS.processed.masks_dir)
    
    if len(dataset) == 0:
        log.error("no_tiles_found_for_training")
        return {"error": "No tiles found in processed directory"}
        
    log.info("dataset_loaded", total_tiles=len(dataset))
    
    # Split train/val (80/20)
    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = random_split(
        dataset, [train_size, val_size],
        generator=torch.Generator().manual_seed(42)
    )
    
    train_loader = DataLoader(
        train_dataset, 
        batch_size=PHASE2_BATCH_SIZE, 
        shuffle=True, 
        num_workers=4,
        pin_memory=True
    )
    val_loader = DataLoader(
        val_dataset, 
        batch_size=PHASE2_BATCH_SIZE, 
        shuffle=False, 
        num_workers=4,
        pin_memory=True
    )
    
    # Load model
    legacy_ckpt = Path("segformer_deepglobe_phase1.pth")
    if legacy_ckpt.exists():
        model = convert_phase1_legacy_checkpoint(legacy_ckpt)
        # Save to the canonical paths so from_latest() works in the future
        model.save(PATHS.checkpoints.deepglobe_pretrain, epoch=0, val_iou=0.0)
    else:
        model = RoadSegFormer.from_latest()
        
    # Setup Trainer
    trainer = Trainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader
    )
    
    # Run Phase 2
    trainer.run_phase2()
    
    log.info("phase2_training_complete", ckpt=str(PATHS.checkpoints.india_finetune))
    return {"status": "success", "checkpoint": str(PATHS.checkpoints.india_finetune)}


if __name__ == "__main__":
    run()
