"""FIREGUARD AI - Phase 6 Evidence Tests"""

import unittest
from ml.evidence.service import EvidenceService, _sanitize_filename
from ml.evidence.repository import EvidenceRepository
from ml.inference.schemas import Detection, DetectionResult, FireEvent


class TestEvidenceService(unittest.TestCase):

    def setUp(self):
        self.repo = EvidenceRepository(db_path=":memory:")
        self.service = EvidenceService(repository=self.repo)

    def test_create_evidence(self):
        det = DetectionResult(
            detections=[Detection(class_id=0, class_name="fire", confidence=0.9, x1=10, y1=10, x2=100, y2=100)],
            image_height=640, image_width=640, inference_time_ms=50.0
        )
        event = FireEvent(
            event_id="evt_1", timestamp="2026-08-01T12:00:00Z",
            fire_detected=True, fire_confidence=0.9, smoke_confidence=0.1,
            severity="HIGH", risk_score=80.0, detection_count=1,
        )
        ev = self.service.create_evidence("inc_1", det, event, source_type="CAMERA")
        self.assertFalse(ev.is_demo)
        self.assertEqual(ev.source_type, "CAMERA")

    def test_persistent_retrieval(self):
        det = DetectionResult(detections=[], image_height=640, image_width=640)
        event = FireEvent(
            event_id="evt_2", timestamp="2026-08-01T12:00:00Z",
            fire_detected=True, fire_confidence=0.7, smoke_confidence=0.2,
            severity="MODERATE", risk_score=55.0, detection_count=1,
        )
        ev = self.service.create_evidence("inc_2", det, event)
        retrieved = self.service.get_evidence(ev.evidence_id)
        self.assertIsNotNone(retrieved)


class TestFilenameSanitization(unittest.TestCase):

    def test_safe_filename(self):
        self.assertEqual(_sanitize_filename("test.jpg"), "test.jpg")

    def test_path_traversal(self):
        result = _sanitize_filename("../../etc/passwd")
        self.assertNotIn("..", result)
        self.assertNotIn("/", result)

    def test_special_characters(self):
        result = _sanitize_filename("file<>name|test.jpg")
        self.assertNotIn("<", result)
        self.assertNotIn(">", result)


if __name__ == "__main__":
    unittest.main()
