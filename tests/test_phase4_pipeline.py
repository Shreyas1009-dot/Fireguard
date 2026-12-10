"""FIREGUARD AI - Phase 4.2 Inference Pipeline Unit & Integration Test Suite

Tests the unified InferencePipeline engine orchestrating Detector,
TemporalVerifier, and RiskEngine in mock and plug-and-play real modes.
"""

import os
import unittest
import numpy as np

from ml.inference.schemas import Detection, DetectionResult, FireEvent
from ml.inference.detector import FireSmokeDetector
from ml.inference.temporal import TemporalState
from ml.inference.pipeline import InferencePipeline, PipelineOutput


class TestPhase4Pipeline(unittest.TestCase):

    def test_01_pipeline_init_mock_and_real(self):
        """Verify InferencePipeline initialization defaults and mock mode flags."""
        pipeline_mock = InferencePipeline(use_mock=True)
        self.assertTrue(pipeline_mock.use_mock)
        self.assertTrue(pipeline_mock.detector.use_mock)

        # Real mode when model path does not exist should raise FileNotFoundError
        if not os.path.exists("ml/models/yolo26n_dfire_best.pt"):
            with self.assertRaises(FileNotFoundError):
                InferencePipeline(use_mock=False)

    def test_02_single_frame_processing(self):
        """Verify processing a single frame returns a complete PipelineOutput."""
        pipeline = InferencePipeline(use_mock=True)
        
        # Inject mock detections into detector
        mock_dets = [
            Detection(class_id=0, class_name="fire", confidence=0.82, x1=100, y1=100, x2=200, y2=200),
            Detection(class_id=1, class_name="smoke", confidence=0.65, x1=50, y1=50, x2=300, y2=300)
        ]
        pipeline.detector.set_mock_detections(mock_dets)

        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
        output = pipeline.process_frame(dummy_img, location="Sector 4 Camera")

        self.assertIsInstance(output, PipelineOutput)
        self.assertIsInstance(output.detection_result, DetectionResult)
        self.assertIsInstance(output.temporal_state, TemporalState)
        self.assertIsInstance(output.fire_event, FireEvent)

        self.assertTrue(output.detection_result.has_fire)
        self.assertEqual(output.temporal_state.consecutive_fire_frames, 1)
        self.assertEqual(output.fire_event.location, "Sector 4 Camera")

    def test_03_multi_frame_sequence_confirmation(self):
        """Verify multi-frame sequence progresses from UNCONFIRMED to CONFIRMED event state."""
        pipeline = InferencePipeline(use_mock=True, required_consecutive=3)

        mock_dets = [
            Detection(class_id=0, class_name="fire", confidence=0.90, x1=100, y1=100, x2=200, y2=200)
        ]
        pipeline.detector.set_mock_detections(mock_dets)
        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)

        # Frame 1 -> consecutive = 1, UNCONFIRMED
        out1 = pipeline.process_frame(dummy_img)
        self.assertEqual(out1.temporal_state.consecutive_fire_frames, 1)
        self.assertFalse(out1.temporal_state.is_confirmed)
        self.assertEqual(out1.fire_event.status, "UNCONFIRMED")

        # Frame 2 -> consecutive = 2, UNCONFIRMED
        out2 = pipeline.process_frame(dummy_img)
        self.assertEqual(out2.temporal_state.consecutive_fire_frames, 2)
        self.assertFalse(out2.temporal_state.is_confirmed)
        self.assertEqual(out2.fire_event.status, "UNCONFIRMED")

        # Frame 3 -> consecutive = 3, CONFIRMED
        out3 = pipeline.process_frame(dummy_img)
        self.assertEqual(out3.temporal_state.consecutive_fire_frames, 3)
        self.assertTrue(out3.temporal_state.is_confirmed)
        self.assertEqual(out3.fire_event.status, "CONFIRMED")
        self.assertGreaterEqual(out3.fire_event.risk_score, 50.0)

    def test_04_pipeline_reset_between_streams(self):
        """Verify pipeline reset clears temporal state across video streams."""
        pipeline = InferencePipeline(use_mock=True, required_consecutive=3)

        mock_dets = [
            Detection(class_id=0, class_name="fire", confidence=0.88, x1=10, y1=10, x2=50, y2=50)
        ]
        pipeline.detector.set_mock_detections(mock_dets)
        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)

        # Process 2 frames
        pipeline.process_frame(dummy_img)
        pipeline.process_frame(dummy_img)
        self.assertEqual(pipeline.temporal_verifier.consecutive_fire_frames, 2)

        # Reset pipeline for a new stream
        pipeline.reset()
        self.assertEqual(pipeline.temporal_verifier.consecutive_fire_frames, 0)
        self.assertFalse(pipeline.temporal_verifier.is_confirmed)

        # Process frame on new stream -> consecutive starts at 1
        out_new = pipeline.process_frame(dummy_img)
        self.assertEqual(out_new.temporal_state.consecutive_fire_frames, 1)
        self.assertFalse(out_new.temporal_state.is_confirmed)


if __name__ == "__main__":
    unittest.main()
