"""
src/models/registry.py
======================
Phase E: Registry
"""

from pathlib import Path
from src.config.paths import PATHS
from src.models.exceptions import CheckpointNotFoundError

class ModelRegistry:
    """Registry exposing logical model access."""
    
    _REGISTRY = {
        "Phase 1": PATHS.checkpoints.root / "segformer_deepglobe_phase1.pth",
        "Phase 2": PATHS.checkpoints.root / "segformer_sentinel_phase2.pth",
    }
    
    @classmethod
    def get_path(cls, logical_name: str) -> Path:
        if logical_name not in cls._REGISTRY:
            raise CheckpointNotFoundError(f"Logical name '{logical_name}' not in registry.")
        
        path = cls._REGISTRY[logical_name]
        
        if not path.exists() and path.suffix == ".pth":
            dir_path = path.with_suffix("")
            if dir_path.exists() and dir_path.is_dir():
                return dir_path
                
        return path

def load_phase1_model():
    from src.models.loader import load_model
    return load_model(ModelRegistry.get_path("Phase 1"))

def load_phase2_model():
    from src.models.loader import load_model
    return load_model(ModelRegistry.get_path("Phase 2"))
