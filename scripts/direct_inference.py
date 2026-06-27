import os
import argparse
import torch
import cv2
import numpy as np
import matplotlib.pyplot as plt
from transformers import SegformerForSemanticSegmentation
import torch.nn as nn
from skimage import morphology
from structlog import get_logger

log = get_logger()

def predict_on_image(image_path: str, model_path: str, output_path: str):
    """
    Directly feeds a normal .jpg/.png image to the model and saves the predicted road mask.
    """
    if not os.path.exists(image_path):
        log.error("input_image_not_found", path=image_path)
        return
        
    if not os.path.exists(model_path):
        log.error("model_not_found", path=model_path)
        return

    # 1. Load and Preprocess Image
    log.info("loading_image", path=image_path)
    image = cv2.imread(image_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Store original for side-by-side comparison
    original_h, original_w = image.shape[:2]
    original_vis = image.copy()
    
    # Resize to exactly 512x512 for the model
    image = cv2.resize(image, (512, 512))
    
    # Normalize (HWC to CHW and ImageNet stats)
    image = image.astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406]).reshape(1, 1, 3)
    std = np.array([0.229, 0.224, 0.225]).reshape(1, 1, 3)
    image = (image - mean) / std
    image = np.transpose(image, (2, 0, 1)) # to CHW
    
    # Add batch dimension
    image_tensor = torch.tensor(image, dtype=torch.float32).unsqueeze(0)
    
    # 2. Load Model
    log.info("loading_model", path=model_path)
    model = SegformerForSemanticSegmentation.from_pretrained(
        "nvidia/segformer-b2-finetuned-ade-512-512",
        ignore_mismatched_sizes=True,
        use_safetensors=True
    )
    model.decode_head.classifier = nn.Conv2d(768, 1, kernel_size=1)
    
    state_dict = torch.load(model_path, map_location="cpu")
    model.load_state_dict(state_dict, strict=False)
    model.eval()
    
    # 3. Direct Inference
    log.info("running_inference")
    with torch.no_grad():
        outputs = model(pixel_values=image_tensor)
        # Interpolate back to original input size
        logits = nn.functional.interpolate(
            outputs.logits, size=(original_h, original_w), mode="bilinear", align_corners=False
        )
        pred = torch.sigmoid(logits)
        pred_mask = (pred > 0.5).squeeze().cpu().numpy()
        
    # 4. Morphological Cleaning Pipeline
    log.info("saving_result", path=output_path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    prob_map = pred.squeeze().cpu().numpy()
    
    # Step 1: Raw prediction at 0.5
    raw_mask = (prob_map > 0.50).astype(np.uint8)
    
    # Step 2: Remove small blobs (buildings are compact, roads are elongated)
    # min_size=300 removes anything smaller than 300 pixels (small building patches)
    cleaned = morphology.remove_small_objects(raw_mask.astype(bool), min_size=300)
    cleaned = cleaned.astype(np.uint8)
    
    # Step 3: Skeletonize — compress blobs into 1-pixel-thin centerlines (road skeleton)
    skeleton = morphology.skeletonize(cleaned)
    skeleton = skeleton.astype(np.uint8)
    
    # Step 4: Dilate skeleton slightly for visibility
    kernel = np.ones((2, 2), np.uint8)
    skeleton_vis = cv2.dilate(skeleton, kernel, iterations=1)
    
    plt.figure(figsize=(22, 5))
    
    plt.subplot(1, 5, 1)
    plt.title("Original\n(Silk Board)")
    plt.imshow(original_vis)
    plt.axis("off")
    
    plt.subplot(1, 5, 2)
    plt.title("Raw Prediction\n(Blobs = Road+Buildings)")
    plt.imshow(raw_mask, cmap="gray")
    plt.axis("off")
    
    plt.subplot(1, 5, 3)
    plt.title("After Blob Removal\n(Small buildings removed)")
    plt.imshow(cleaned, cmap="gray")
    plt.axis("off")
    
    plt.subplot(1, 5, 4)
    plt.title("Skeletonized\n(1px Road Centerlines)")
    plt.imshow(skeleton_vis, cmap="gray")
    plt.axis("off")
    
    plt.subplot(1, 5, 5)
    plt.title("Overlay on Map\n(Road Network)")
    plt.imshow(original_vis)
    # Overlay skeleton in bright red
    overlay = np.zeros((*skeleton_vis.shape, 4))
    overlay[skeleton_vis > 0] = [1, 0, 0, 0.9]  # Red roads
    plt.imshow(overlay)
    plt.axis("off")
    
    plt.suptitle("Phase 2 Occlusion-Robust Road Extraction Pipeline", fontsize=13, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    
    print(f"\n✅ Direct Inference Complete! Skeleton saved to: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Direct Image Inference for Road Extraction")
    parser.add_argument("--image", type=str, required=True, help="Path to input .jpg or .png image")
    parser.add_argument("--model", type=str, default="checkpoints/segformer_sentinel_phase2.pth", help="Path to model .pth file")
    parser.add_argument("--output", type=str, default="outputs/test_results/direct_inference_result.png", help="Path to save result")
    
    args = parser.parse_args()
    predict_on_image(args.image, args.model, args.output)
