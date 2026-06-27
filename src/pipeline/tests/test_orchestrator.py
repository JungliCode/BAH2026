import unittest
import numpy as np
import tempfile
import cv2
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.pipeline.orchestrator import PipelineOrchestrator, run_pipeline

class TestPipelineOrchestrator(unittest.TestCase):
    def setUp(self):
        # Create a temporary image
        self.temp_dir = tempfile.TemporaryDirectory()
        self.img_path = Path(self.temp_dir.name) / "test_img.jpg"
        dummy_img = np.zeros((256, 256, 3), dtype=np.uint8)
        cv2.imwrite(str(self.img_path), dummy_img)
        
    def tearDown(self):
        self.temp_dir.cleanup()
        
    @patch('src.services.segmentation.SegmentationService.initialize')
    @patch('src.services.segmentation.SegmentationService.run')
    def test_e2e_pipeline_with_mocked_segmentation(self, mock_seg_run, mock_seg_init):
        # Create a mock mask that has a simple cross shape to ensure skeletonization finds a graph
        mock_mask = np.zeros((256, 256), dtype=np.uint8)
        mock_mask[128, 50:200] = 1 # Horizontal road
        mock_mask[50:200, 128] = 1 # Vertical road intersecting it
        
        mock_seg_run.return_value = mock_mask
        
        metadata = {
            "bbox": (77.5, 12.9, 77.6, 13.0),
            "crs": "EPSG:4326"
        }
        
        # We don't want to save output to actual disk in tests unless we provide output_dir
        output_dir = Path(self.temp_dir.name) / "outputs"
        
        # Run orchestrator
        orchestrator = PipelineOrchestrator()
        
        # Initialize
        orchestrator.initialize_all()
        mock_seg_init.assert_called_once()
        
        # Run
        result = orchestrator.run(self.img_path, metadata=metadata, output_dir=str(output_dir))
        
        # Assertions
        self.assertEqual(result.status, "success")
        self.assertIsNotNone(result.road_mask)
        self.assertIsNotNone(result.processed_features)
        self.assertIsNotNone(result.graph)
        self.assertIsNotNone(result.analysis_report)
        
        # Check Graph properties (the cross should create at least one junction and a few edges)
        self.assertGreater(result.graph.number_of_nodes(), 0)
        self.assertGreater(result.graph.number_of_edges(), 0)
        
        # Check Analysis report properties
        self.assertIn("resilience_metrics", result.analysis_report.__dict__)
        self.assertIn("gatekeeper_nodes", result.analysis_report.__dict__)
        
        # Shutdown
        orchestrator.shutdown_all()
        
if __name__ == '__main__':
    unittest.main()
