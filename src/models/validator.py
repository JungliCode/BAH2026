"""
src/models/validator.py
=======================
Phase D: Validation
"""

import torch
import torch.nn as nn
import logging

from src.models.exceptions import ModelValidationError

log = logging.getLogger("models.validator")

def validate_model(model: nn.Module) -> bool:
    """
    Performs a lightweight sanity check on the loaded model.
    Checks:
    - Supports eval()
    - Contains parameters
    - Exposes forward()
    - Executes a minimal forward pass.
    """
    log.info("Validating loaded model.")
    
    try:
        model.eval()
    except Exception as e:
        log.error(f"Model does not support eval(): {e}")
        raise ModelValidationError(f"eval() failed: {e}")
        
    try:
        params = list(model.parameters())
        if len(params) == 0:
            raise ModelValidationError("Model contains no parameters.")
    except Exception as e:
        log.error(f"Failed to extract parameters: {e}")
        raise ModelValidationError(f"parameter extraction failed: {e}")
        
    if not hasattr(model, "forward"):
        raise ModelValidationError("Model does not expose forward().")
        
    # Lightweight forward pass
    try:
        # standard dummy tensor for SegFormer
        dummy_input = torch.randn(1, 3, 224, 224)
        with torch.no_grad():
            outputs = model(dummy_input)
            
        log.info(f"Model validation successful. Forward pass output type: {type(outputs)}")
        return True
    except Exception as e:
        log.error(f"Forward pass failed during validation: {e}")
        raise ModelValidationError(f"forward() failed: {e}")
