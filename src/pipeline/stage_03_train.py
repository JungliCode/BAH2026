"""
src/pipeline/stage_03_train.py
==============================
Stage 3 — Phase 2 Training (Occlusion-Robust Fine-tuning)
Loads Sentinel-2 (.npy) images and OSM masks, fine-tunes Phase 1 weights.
"""

import os
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from transformers import SegformerForSemanticSegmentation
import pytorch_lightning as pl
from structlog import get_logger

from src.config.settings import settings

log = get_logger()

PROCESSED_DIR = settings.data_root / "processed"

class SentinelDataset(Dataset):
    def __init__(self, data_dir: Path, pairs: list):
        """pairs: list of (image_path, mask_path) tuples — guaranteed matched."""
        self.pairs = pairs
        
    def __len__(self):
        return len(self.pairs)
        
    def __getitem__(self, idx):
        img_path, mask_path = self.pairs[idx]
        image = np.load(img_path)
        mask = np.load(mask_path)
        
        # Fix Shape: (H, W, C) -> (C, H, W)
        if len(image.shape) == 3 and image.shape[-1] == 3:
            image = np.transpose(image, (2, 0, 1))
            
        # Normalize (ImageNet stats matching Phase 1)
        image = image.astype(np.float32)
        if image.max() > 2.0:
            image = image / 255.0
            
        mean = np.array([0.485, 0.456, 0.406]).reshape(3, 1, 1)
        std = np.array([0.229, 0.224, 0.225]).reshape(3, 1, 1)
        image = (image - mean) / std
        
        image = torch.tensor(image, dtype=torch.float32)
        mask = torch.tensor(mask, dtype=torch.float32)
        if mask.dim() == 2:
            mask = mask.unsqueeze(0)
            
        return image, mask


def build_guaranteed_pairs(data_dir: Path) -> list:
    """Build guaranteed image-mask pairs by matching filenames."""
    tiles_dir = data_dir / "tiles"
    masks_dir = data_dir / "masks"
    
    pairs = []
    tile_files = sorted(list(tiles_dir.glob("*.npy")))
    
    for tile in tile_files:
        # Derive expected mask filename: T43PHQ_..._r0000_c0000.npy -> T43PHQ_..._r0000_c0000_mask.npy
        mask_name = tile.stem + "_mask.npy"
        mask_path = masks_dir / mask_name
        if mask_path.exists():
            pairs.append((tile, mask_path))
        else:
            log.warning("mask_not_found_for_tile", tile=tile.name)
            
    log.info("pairs_built", total_matched_pairs=len(pairs), total_tiles=len(tile_files))
    return pairs


class Phase2Segformer(pl.LightningModule):
    def __init__(self, learning_rate=5e-5):
        super().__init__()
        self.learning_rate = learning_rate
        self.model = SegformerForSemanticSegmentation.from_pretrained(
            "nvidia/segformer-b2-finetuned-ade-512-512",
            ignore_mismatched_sizes=True,
            use_safetensors=True
        )
        self.model.decode_head.classifier = nn.Conv2d(768, 1, kernel_size=1)
        
        # --- TRUE TRANSFER LEARNING ---
        # Freeze encoder, only train decode_head for Sentinel-2 adaptation
        for param in self.model.segformer.parameters():
            param.requires_grad = False
            
        self.loss_fn = nn.BCEWithLogitsLoss()

    def forward(self, pixel_values):
        outputs = self.model(pixel_values=pixel_values)
        return nn.functional.interpolate(
            outputs.logits, size=pixel_values.shape[-2:], mode="bilinear", align_corners=False
        )

    def training_step(self, batch, batch_idx):
        images, masks = batch
        loss = self.loss_fn(self(images), masks)
        self.log("train_loss", loss, prog_bar=True)
        return loss

    def validation_step(self, batch, batch_idx):
        images, masks = batch
        loss = self.loss_fn(self(images), masks)
        self.log("val_loss", loss, prog_bar=True)
        return loss

    def configure_optimizers(self):
        return torch.optim.AdamW(self.parameters(), lr=self.learning_rate)


def run():
    log.info("starting_phase2_training")
    
    global PROCESSED_DIR
    
    # Check if PROCESSED_DIR exists and contains tiles and masks folders
    if not (PROCESSED_DIR / "tiles").exists() or not (PROCESSED_DIR / "masks").exists():
        log.warning("exact_path_not_found_searching...", expected=str(PROCESSED_DIR))
        found = False
        for path in Path('.').rglob('tiles'):
            if path.is_dir() and (path.parent / "masks").exists():
                PROCESSED_DIR = path.parent
                found = True
                log.info("found_data_folder", new_path=str(PROCESSED_DIR))
                break
                
        if not found:
            log.error("processed_data_missing", path=str(PROCESSED_DIR))
            return

    # Build guaranteed tile-mask pairs
    all_pairs = build_guaranteed_pairs(PROCESSED_DIR)
    if len(all_pairs) == 0:
        log.error("no_matched_pairs_found")
        return
    
    # 80/20 Train/Validation Split (ISRO standard)
    import random
    random.seed(42)
    random.shuffle(all_pairs)
    split = int(0.8 * len(all_pairs))
    train_pairs = all_pairs[:split]
    val_pairs = all_pairs[split:]
    
    # Unique monsoon scene analysis
    scenes = set()
    for img_path, _ in all_pairs:
        parts = img_path.name.split('_')
        if len(parts) > 1:
            scenes.add(parts[1][:8]) # YYYYMMDD
    log.info("dataset_ready", total=len(all_pairs), train=len(train_pairs), val=len(val_pairs), monsoon_scenes=list(scenes))
    
    train_dataset = SentinelDataset(PROCESSED_DIR, train_pairs)
    val_dataset = SentinelDataset(PROCESSED_DIR, val_pairs)
    
    train_loader = DataLoader(train_dataset, batch_size=4, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_dataset, batch_size=4, shuffle=False, num_workers=2)
    
    model = Phase2Segformer()
    
    # Load Phase 1 weights!
    phase1_weights = "segformer_deepglobe_phase1.pth"
    if not os.path.exists(phase1_weights) and os.path.exists("/content/segformer_deepglobe_phase1.pth"):
        phase1_weights = "/content/segformer_deepglobe_phase1.pth"
        
    if os.path.exists(phase1_weights):
        log.info("loading_phase1_weights", path=phase1_weights)
        state_dict = torch.load(phase1_weights, map_location="cpu")
        model.load_state_dict(state_dict, strict=False)
    else:
        log.error("phase1_weights_not_found_aborting", path=phase1_weights)
        raise FileNotFoundError(f"Phase 1 weights are strictly required for Phase 2. Path not found: {phase1_weights}")
    
    # Setup Trainer — 30 epochs for proper convergence on 10m Sentinel-2 data
    trainer = pl.Trainer(
        max_epochs=30,
        accelerator="gpu" if torch.cuda.is_available() else "cpu",
        devices=1,
        precision="16-mixed" if torch.cuda.is_available() else "32-true",
        default_root_dir=str(settings.logs_dir)
    )
    
    log.info("training_phase2_start", epochs=30, train_batches=len(train_loader), val_batches=len(val_loader))
    trainer.fit(model, train_loader, val_loader)
    
    # Save Phase 2 weights
    out_path = settings.checkpoints_dir / "segformer_sentinel_phase2.pth"
    os.makedirs(settings.checkpoints_dir, exist_ok=True)
    torch.save(model.state_dict(), out_path)
    log.info("training_phase2_complete", saved_to=str(out_path))

if __name__ == "__main__":
    run()
