import torch
import torch.nn as nn
from src.models.segformer import RoadSegFormer

class RoadNetworkPredictor:
    """
    Handles inference logic for the RoadSegFormer model, ensuring compatibility 
    across differently trained architectures (e.g. 1-class vs 2-class outputs).
    """
    def __init__(self, model: RoadSegFormer):
        self.model = model
        
    def predict_mask(
        self,
        pixel_values: torch.Tensor,
        threshold: float = 0.5,
    ) -> torch.Tensor:
        """
        Full-resolution binary road mask prediction.
        Returns uint8 tensor of shape (B, H, W) with values 0 or 1.
        """
        self.model.eval()
        with torch.no_grad():
            logits = self.model(pixel_values)               # (B, num_classes, H//4, W//4)
            # Upsample to input resolution
            upsampled = nn.functional.interpolate(
                logits,
                size=pixel_values.shape[-2:],         # (H, W)
                mode="bilinear",
                align_corners=False,
            )
            
            num_classes = upsampled.shape[1]
            if num_classes == 1:
                # 1-class setup (binary segmentation via single channel)
                probs = torch.sigmoid(upsampled)
                road_probs = probs[:, 0, :, :]
            else:
                # 2-class setup (binary segmentation via softmax)
                probs = torch.softmax(upsampled, dim=1)
                road_probs = probs[:, 1, :, :]
                
            binary = (road_probs > threshold).to(torch.uint8)
            
        return binary
