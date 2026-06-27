import unittest
from pathlib import Path
from src.models.inspector import inspect_checkpoint
from src.models.metadata import extract_metadata
from src.models.validator import validate_model
from src.models.loader import load_model
from src.models.registry import ModelRegistry, load_phase1_model, load_phase2_model
from src.models.exceptions import CheckpointNotFoundError, InvalidCheckpointFormatError, ModelValidationError
import torch

class TestCheckpointValidation(unittest.TestCase):

    def setUp(self):
        self.phase1_path = ModelRegistry.get_path("Phase 1")
        self.phase2_path = ModelRegistry.get_path("Phase 2")
        self.invalid_path = Path("d:/ISRO/BAH2026/checkpoints/does_not_exist")

    def test_invalid_checkpoint_handling(self):
        """Test that invalid paths raise the expected exception during inspection."""
        with self.assertRaises(CheckpointNotFoundError):
            inspect_checkpoint(self.invalid_path)

        with self.assertRaises(CheckpointNotFoundError):
            load_model(self.invalid_path)

    def test_registry_lookup(self):
        """Test registry exposes correct logic names."""
        self.assertTrue(self.phase1_path.exists())
        self.assertTrue(self.phase2_path.exists())
        
        with self.assertRaises(CheckpointNotFoundError):
            ModelRegistry.get_path("Non-existent Phase")

    def test_successful_inspection_phase1(self):
        """Test Phase 1 inspection returns valid dictionary."""
        report = inspect_checkpoint(self.phase1_path)
        self.assertIn("serialization_format", report)
        self.assertEqual(report["serialization_format"], "Unzipped PyTorch Checkpoint Directory")
        self.assertTrue(report["is_state_dict"])
        self.assertGreater(report["tensor_count"], 0)

    def test_successful_inspection_phase2(self):
        """Test Phase 2 inspection returns valid dictionary."""
        report = inspect_checkpoint(self.phase2_path)
        self.assertIn("serialization_format", report)
        self.assertEqual(report["serialization_format"], "Unzipped PyTorch Checkpoint Directory")
        self.assertTrue(report["is_state_dict"])
        self.assertGreater(report["tensor_count"], 0)

    def test_metadata_extraction(self):
        """Test metadata extraction from inspection report."""
        report = inspect_checkpoint(self.phase1_path)
        metadata = extract_metadata(report)
        self.assertEqual(metadata.architecture, "SegFormer")
        self.assertEqual(metadata.backbone, "mit-b2")
        self.assertEqual(metadata.num_classes, 2)
        self.assertEqual(metadata.serialization_format, "Unzipped PyTorch Checkpoint Directory")
        self.assertTrue(metadata.is_state_dict)

    def test_loader_correctness_and_validation(self):
        """Test that loader successfully restores models and validator approves them."""
        # Test Phase 1
        model_p1 = load_phase1_model()
        self.assertIsNotNone(model_p1)
        self.assertTrue(validate_model(model_p1))
        
        # Test Phase 2
        model_p2 = load_phase2_model()
        self.assertIsNotNone(model_p2)
        self.assertTrue(validate_model(model_p2))

if __name__ == "__main__":
    unittest.main()
