# Models Module (AI Integration)

## Purpose
This module contains the core AI engine of the system. It is responsible for semantic segmentation—identifying road pixels in satellite imagery.

## Key Responsibilities
*   **Model Architecture**: Implements SegFormer-B2, a transformer-based segmentation model known for its balance of accuracy and efficiency.
*   **Fine-Tuning**: Orchestrates a two-phase training strategy:
    *   Phase 1: Pre-training on the global DeepGlobe dataset.
    *   Phase 2: Fine-tuning on high-resolution Indian datasets (Cartosat/Resourcesat).
*   **Inference**: Runs the trained model over Bengaluru satellite tiles to generate road probability maps.
*   **Losses & Metrics**: Implements custom loss functions (e.g., Focal + Dice) to handle the extreme class imbalance of thin road structures.

## Integration
This module receives tiled data from **Preprocessing**. During inference, it produces probabilistic road masks, which are passed to the **Postprocessing** module for vectorization.
