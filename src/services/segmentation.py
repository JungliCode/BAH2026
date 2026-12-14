import numpy as np
import torch

from src.models.predictor import RoadNetworkPredictor
from src.models.registry import load_phase1_model, load_phase2_model
from src.services.base import BaseService
from src.utils.logger import get_logger

log = get_logger(__name__, component="segmentation_service")


class SegmentationService(BaseService):
    def __init__(self, phase: int = 2, tta: bool = False) -> None:
        self.phase = phase
        self.tta = tta
        self.model = None
        self.predictor: RoadNetworkPredictor | None = None
        self.last_prob_map: np.ndarray | None = None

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

    def predict_proba(self, image: np.ndarray) -> np.ndarray:
        """Return soft road probability map in [0, 1] using Hann-blended tiled inference."""
        if self.predictor is None:
            raise RuntimeError("Service not initialized. Call .initialize() first.")
        if image.ndim != 3:
            raise ValueError(f"Expected 3D image array, got {image.ndim}D")

        prob_map = self.predictor.predict_proba_tiled(image, tta=self.tta)
        self.last_prob_map = prob_map
        return prob_map

    def run(self, image: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        """Predict binary uint8 road mask and cache the soft probability map."""
        prob_map = self.predict_proba(image)
        return (prob_map > threshold).astype(np.uint8)

    def shutdown(self) -> None:
        self.model = None
        self.predictor = None
        self.last_prob_map = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        log.info("SegmentationService shutdown")
