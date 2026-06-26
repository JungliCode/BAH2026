# Preprocessing Module

## Purpose
The Preprocessing module transforms raw, heterogeneous geospatial data into standardized, normalized tensors suitable for machine learning.

## Key Responsibilities
*   **Tiling**: Slices massive satellite rasters (e.g., Sentinel-2, Cartosat) into smaller, manageable chunks (e.g., 512x512 pixels) for GPU processing.
*   **Mask Generation**: Rasterizes vector ground truth data (OSM roads) to create binary masks for AI training.
*   **Augmentation**: Applies spatial and color augmentations during training to improve AI model robustness.
*   **Normalization**: Scales pixel values to standard ranges expected by the neural networks.

## Integration
Takes inputs from the **Ingestion** module and feeds directly into the **Models** module for both training and inference (prediction) pipelines.
