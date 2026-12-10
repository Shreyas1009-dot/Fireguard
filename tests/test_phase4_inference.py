"""FIREGUARD AI - Phase 4.1 Unit & Integration Test Suite

Tests detection schemas, FireSmokeDetector class mapping, mock mode,
unexpected class ID handling, temporal verifier persistence, and
risk engine score/severity outputs.
"""

import os
import unittest
import numpy as np

from ml.inference.schemas import Detection, DetectionResult, FireEvent
from ml.inference.detector import FireSmokeDetector, CLASS_MAP
from ml.inference.temporal import TemporalVerifier, TemporalState
from ml.inference.risk_engine import RiskEngine


class TestPhase4Inference(unittest.TestCase):

    def test_01_class_mapping_strictness(self):
        """Verify strict class mapping: 0 = fire, 1 = smoke."""
        self.assertEqual(CLASS_MAP[0], "fire")
        self.assertEqual(CLASS_MAP[1], "smoke")
        self.assertEqual(len(CLASS_MAP), 2)

    def test_02_detection_schemas(self):
        """Verify Detection, DetectionResult, and FireEvent schemas."""
        det_fire = Detection(
            class_id=0,
            class_name="fire",
            confidence=0.88,
            x1=10.0, y1=20.0, x2=100.0, y2=150.0
        )
        det_smoke = Detection(
            class_id=1,
            class_name="smoke",
            confidence=0.72,
            x1=50.0, y1=60.0, x2=200.0, y2=250.0
        )

        res = DetectionResult(
            detections=[det_fire, det_smoke],
            image_height=640,
            image_width=640,
            inference_time_ms=12.5
        )

        self.assertTrue(res.has_fire)
        self.assertTrue(res.has_smoke)
        self.assertEqual(res.max_fire_confidence, 0.88)
        self.assertEqual(res.max_smoke_confidence, 0.72)

        evt = FireEvent(
            event_id="evt_test_123",
            timestamp="2026-08-23T18:00:00Z",
            fire_detected=True,
            fire_confidence=0.88,
            smoke_confidence=0.72,
            severity="HIGH",
            risk_score=65.4,
            detection_count=2,
            location="Zone A",
            status="CONFIRMED"
        )
        self.assertEqual(evt.event_id, "evt_test_123")
        self.assertEqual(evt.status, "CONFIRMED")

    def test_03_temporal_verifier_confirmation_and_reset(self):
        """Verify TemporalVerifier confirms after required consecutive frames and resets correctly."""
        verifier = TemporalVerifier(required_consecutive=3, fire_confidence_threshold=0.50)
        self.assertFalse(verifier.is_confirmed)
        self.assertEqual(verifier.consecutive_fire_frames, 0)

        det_fire_high = Detection(0, "fire", 0.85, 0, 0, 10, 10)
        det_fire_low = Detection(0, "fire", 0.30, 0, 0, 10, 10)
        det_smoke = Detection(1, "smoke", 0.90, 0, 0, 10, 10)

        # Frame 1: Qualifying fire (consecutive = 1, unconfirmed)
        s1 = verifier.process_frame([det_fire_high])
        self.assertEqual(s1.consecutive_fire_frames, 1)
        self.assertFalse(s1.is_confirmed)
        self.assertEqual(s1.status, "UNCONFIRMED")

        # Frame 2: Qualifying fire (consecutive = 2, unconfirmed)
        s2 = verifier.process_frame([det_fire_high])
        self.assertEqual(s2.consecutive_fire_frames, 2)
        self.assertFalse(s2.is_confirmed)

        # Frame 3: Qualifying fire (consecutive = 3, CONFIRMED)
        s3 = verifier.process_frame([det_fire_high])
        self.assertEqual(s3.consecutive_fire_frames, 3)
        self.assertTrue(s3.is_confirmed)
        self.assertEqual(s3.status, "CONFIRMED")

        # Frame 4: Fire disappears (only smoke present) -> RESET
        s4 = verifier.process_frame([det_smoke])
        self.assertEqual(s4.consecutive_fire_frames, 0)
        self.assertFalse(s4.is_confirmed)
        self.assertEqual(s4.status, "RESET")

        # Frame 5: Low confidence fire (< 0.50) -> remains RESET
        s5 = verifier.process_frame([det_fire_low])
        self.assertEqual(s5.consecutive_fire_frames, 0)
        self.assertFalse(s5.is_confirmed)
        self.assertEqual(s5.status, "RESET")

    def test_04_risk_engine_score_range_and_severity(self):
        """Verify RiskEngine outputs range 0-100 and correct severity levels."""
        engine = RiskEngine()

        # Zero inputs -> score 0.0, LOW severity
        score_low, sev_low = engine.calculate_risk(
            fire_confidence=0.0,
            smoke_confidence=0.0,
            persistence_count=0,
            affected_area_ratio=0.0
        )
        self.assertEqual(score_low, 0.0)
        self.assertEqual(sev_low, "LOW")

        # Moderate inputs
        score_mod, sev_mod = engine.calculate_risk(
            fire_confidence=0.4,
            smoke_confidence=0.3,
            persistence_count=2,
            affected_area_ratio=0.05
        )
        self.assertTrue(25.0 <= score_mod < 50.0)
        self.assertEqual(sev_mod, "MODERATE")

        # High inputs
        score_high, sev_high = engine.calculate_risk(
            fire_confidence=0.7,
            smoke_confidence=0.6,
            persistence_count=4,
            affected_area_ratio=0.10
        )
        self.assertTrue(50.0 <= score_high < 75.0)
        self.assertEqual(sev_high, "HIGH")

        # Maximum inputs -> score 100.0, CRITICAL severity
        score_crit, sev_crit = engine.calculate_risk(
            fire_confidence=1.0,
            smoke_confidence=1.0,
            persistence_count=10,
            affected_area_ratio=0.50
        )
        self.assertEqual(score_crit, 100.0)
        self.assertEqual(sev_crit, "CRITICAL")

    def test_05_detector_configuration_defaults(self):
        """Verify FireSmokeDetector configuration options and default use_mock=False behavior."""
        # By default use_mock is False and model path defaults to ml/models/yolo26n_dfire_best.pt
        model_path = "ml/models/yolo26n_dfire_best.pt"
        if not os.path.exists(model_path):
            with self.assertRaises(FileNotFoundError):
                detector = FireSmokeDetector(
                    model_path=model_path,
                    conf_threshold=0.30,
                    iou_threshold=0.50,
                    use_mock=False
                )
        else:
            detector = FireSmokeDetector(
                model_path=model_path,
                conf_threshold=0.30,
                iou_threshold=0.50,
                use_mock=False
            )
            self.assertEqual(detector.conf_threshold, 0.30)
            self.assertEqual(detector.iou_threshold, 0.50)
            self.assertFalse(detector.use_mock)

    def test_06_mock_detector_mode(self):
        """Verify explicit mock mode (use_mock=True) returns injected predictions without real model file."""
        detector = FireSmokeDetector(
            model_path="non_existent_path.pt",
            conf_threshold=0.25,
            iou_threshold=0.45,
            use_mock=True
        )
        self.assertTrue(detector.use_mock)

        mock_dets = [
            Detection(0, "fire", 0.92, 10.0, 20.0, 100.0, 150.0),
            Detection(1, "smoke", 0.78, 50.0, 60.0, 200.0, 250.0)
        ]
        detector.set_mock_detections(mock_dets)

        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
        result = detector.predict(dummy_img)

        self.assertIsInstance(result, DetectionResult)
        self.assertEqual(len(result.detections), 2)
        self.assertTrue(result.has_fire)
        self.assertTrue(result.has_smoke)
        self.assertEqual(result.max_fire_confidence, 0.92)

    def test_07_unexpected_class_id_handling(self):
        """Verify unexpected class IDs (e.g. 2, 99) are rejected with ValueError during detection parsing."""
        from unittest.mock import MagicMock

        detector = FireSmokeDetector(use_mock=True)
        detector.use_mock = False  # Simulate real parsing code execution

        # Create mock Ultralytics result with unexpected class ID 2
        mock_box = MagicMock()
        mock_box.cls = [MagicMock(item=lambda: 2)]
        mock_box.conf = [MagicMock(item=lambda: 0.80)]
        mock_box.xyxy = [[10.0, 20.0, 30.0, 40.0]]

        mock_res = MagicMock()
        mock_res.orig_shape = (640, 640)
        mock_res.boxes = [mock_box]

        mock_yolo = MagicMock()
        mock_yolo.predict.return_value = [mock_res]
        detector.model = mock_yolo

        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)
        with self.assertRaises(ValueError) as ctx:
            detector.predict(dummy_img)

        self.assertIn("Unexpected class ID 2 detected", str(ctx.exception))

    def test_08_end_to_end_mock_inference_pipeline(self):
        """Verify complete end-to-end mock flow: Detection -> TemporalVerifier -> RiskEngine -> FireEvent."""
        detector = FireSmokeDetector(use_mock=True)
        verifier = TemporalVerifier(required_consecutive=3, fire_confidence_threshold=0.50)
        engine = RiskEngine()

        mock_dets = [
            Detection(class_id=0, class_name="fire", confidence=0.88, x1=100.0, y1=100.0, x2=300.0, y2=300.0),
            Detection(class_id=1, class_name="smoke", confidence=0.75, x1=50.0, y1=50.0, x2=400.0, y2=400.0)
        ]
        detector.set_mock_detections(mock_dets)

        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)

        # 1. Run Detector
        det_result = detector.predict(dummy_img)
        self.assertTrue(det_result.has_fire)
        self.assertTrue(det_result.has_smoke)
        self.assertEqual(det_result.max_fire_confidence, 0.88)

        # 2. Run Temporal Verification over 3 consecutive frames
        state1 = verifier.process_frame(det_result)
        self.assertFalse(state1.is_confirmed)

        state2 = verifier.process_frame(det_result)
        self.assertFalse(state2.is_confirmed)

        state3 = verifier.process_frame(det_result)
        self.assertTrue(state3.is_confirmed)
        self.assertEqual(state3.consecutive_fire_frames, 3)

        # 3. Compute Risk Engine output and create FireEvent
        bbox_area = (300.0 - 100.0) * (300.0 - 100.0)
        total_area = 640.0 * 640.0
        affected_area_ratio = bbox_area / total_area

        fire_event = engine.create_fire_event(
            fire_confidence=det_result.max_fire_confidence,
            smoke_confidence=det_result.max_smoke_confidence,
            persistence_count=state3.consecutive_fire_frames,
            detection_count=len(det_result.detections),
            is_confirmed=state3.is_confirmed,
            affected_area_ratio=affected_area_ratio,
            location="Camera 1 - Forest Sector North"
        )

        self.assertIsInstance(fire_event, FireEvent)
        self.assertTrue(fire_event.fire_detected)
        self.assertEqual(fire_event.status, "CONFIRMED")
        self.assertGreaterEqual(fire_event.risk_score, 60.0)
        self.assertIn(fire_event.severity, ["HIGH", "CRITICAL"])
        self.assertEqual(fire_event.location, "Camera 1 - Forest Sector North")


if __name__ == "__main__":
    unittest.main()

