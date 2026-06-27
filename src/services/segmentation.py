import torch
import numpy as np
import cv2

from src.services.base import BaseService
from src.models.registry import load_phase2_model, load_phase1_model
from src.models.predictor import RoadNetworkPredictor
from src.utils.logger import get_logger

log = get_logger(__name__, component="segmentation_service")

class SegmentationService(BaseService):
    def __init__(self, phase: int = 2):
        self.phase = phase
        self.model = None
        self.predictor = None
        
    def initialize(self) -> None:
        if self.model is not None:
            return
            
        log.info(f"Initializing SegmentationService (Phase {self.phase})")
        if self.phase == 2:
            self.model = load_phase2_model()
        else:
            self.model = load_phase1_model()
            
        self.predictor = RoadNetworkPredictor(self.model)
        log.info("SegmentationService initialized successfully")
        
    def run(self, image: np.ndarray) -> np.ndarray:
        if self.predictor is None:
            raise RuntimeError("Service not initialized. Call .initialize() first.")
            
        # Preprocess the image
        # Assuming image is loaded via cv2 and is in RGB format
        if image.ndim != 3:
            raise ValueError(f"Expected 3D image array, got {image.ndim}D")
            
        img_tensor = self._preprocess(image)
        
        # Predict
        binary_mask = self.predictor.predict_mask(img_tensor)
        
        return binary_mask.squeeze().cpu().numpy()
        
    def _preprocess(self, image: np.ndarray) -> torch.Tensor:
        """
        Preprocesses a raw RGB numpy array for the SegFormer model.
        """
        # HWC -> CHW
        img = np.transpose(image, (2, 0, 1))
        img = img.astype(np.float32) / 255.0
        
        mean = np.array([0.485, 0.456, 0.406]).reshape(3, 1, 1)
        std = np.array([0.229, 0.224, 0.225]).reshape(3, 1, 1)
        img = (img - mean) / std
        
        # Convert to tensor and add batch dimension
        device = self.model.device
        img_tensor = torch.tensor(img, dtype=torch.float32).unsqueeze(0).to(device)
        return img_tensor
        
    def shutdown(self) -> None:
        self.model = None
        self.predictor = None
        torch.cuda.empty_cache()
        log.info("SegmentationService shutdown")
