import os
import cv2
import matplotlib.pyplot as plt
from pathlib import Path
from src.pipeline.orchestrator import run_pipeline

image_path = Path("/home/jitendra-gupta/.cache/kagglehub/datasets/balraj98/deepglobe-road-extraction-dataset/versions/2/test/100393_sat.jpg")
output_dir = "outputs/test_results/deepglobe"
os.makedirs(output_dir, exist_ok=True)

print(f"🚀 Running pipeline on {image_path}...")
result = run_pipeline(image_path, output_dir=output_dir)

if result.status == "success":
    print("✅ Success! Saving visual comparison...")
    
    image = cv2.imread(str(image_path))
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    plt.figure(figsize=(15, 5))
    plt.subplot(1, 3, 1)
    plt.title("DeepGlobe Input")
    plt.imshow(image)
    plt.axis("off")
    
    plt.subplot(1, 3, 2)
    plt.title("Phase 2 Prediction Mask")
    plt.imshow(result.road_mask, cmap="gray")
    plt.axis("off")
    
    if result.postprocessing and result.postprocessing.skeleton is not None:
        plt.subplot(1, 3, 3)
        plt.title("Extracted Road Skeleton")
        plt.imshow(result.postprocessing.skeleton, cmap="gray")
        plt.axis("off")
    
    out_img = os.path.join(output_dir, "deepglobe_phase2_result.png")
    plt.savefig(out_img, bbox_inches='tight', dpi=150)
    print(f"📁 Saved visualization to: {out_img}")
else:
    print("❌ Pipeline failed:", result.status)
