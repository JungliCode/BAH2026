"""
src/models/exceptions.py
========================
Custom exceptions for the Checkpoint Validation and Model Loading subsystem.
"""

class CheckpointError(Exception):
    """Base exception for all checkpoint-related errors."""
    pass

class CheckpointNotFoundError(CheckpointError):
    """Raised when a specified checkpoint path does not exist."""
    pass

class InvalidCheckpointFormatError(CheckpointError):
    """Raised when the serialization format of a checkpoint cannot be recognized."""
    pass

class ModelValidationError(CheckpointError):
    """Raised when a loaded model fails the validation sanity checks."""
    pass
