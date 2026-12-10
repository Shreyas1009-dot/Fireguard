"""FIREGUARD AI - Phase 4.7 Evidence & Explainability Unit Tests

Tests EvidenceRecord creation, bounding box metadata storage,
and incident evidence listing.
"""

import unittest

from ml.inference.schemas import Detection, DetectionResult, FireEvent
from ml.evidence.schemas import EvidenceRecord
from ml.evidence.service import EvidenceService


class TestPhase4Evidence(unittest.TestCase):

    def setUp(self):
        self.service = EvidenceService()

    def test_01_create_and_retrieve_evidence(self):
        """Verify evidence creation and retrieval by ID."""
        det1 = Detection(class_id=0, class_name="fire", confidence=0.88, x1=10, y1=10, x2=100, y2=100)
        det_result = DetectionResult(detections=[det1], image_height=640, image_width=640)

        fire_event = FireEvent(
            event_id="evt_ev_1",
            timestamp="2026-08-23T18:00:00Z",
            fire_detected=True,
            fire_confidence=0.88,
            smoke_confidence=0.0,
            severity="HIGH",
            risk_score=65.0,
            detection_count=1,
            status="CONFIRMED"
        )

        record = self.service.create_evidence(
            incident_id="inc_ev_1",
            detection_result=det_result,
            fire_event=fire_event,
            image_ref="camera_north_01.jpg"
        )

        self.assertIsInstance(record, EvidenceRecord)
        self.assertEqual(record.incident_id, "inc_ev_1")
        self.assertEqual(record.image_ref, "camera_north_01.jpg")
        self.assertEqual(len(record.bounding_boxes), 1)
        self.assertEqual(record.bounding_boxes[0]["class_name"], "fire")

        # Retrieve evidence
        retrieved = self.service.get_evidence(record.evidence_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.evidence_id, record.evidence_id)

    def test_02_list_evidence_by_incident(self):
        """Verify listing evidence records for a specific incident."""
        det_result = DetectionResult(detections=[], image_height=640, image_width=640)
        fire_event = FireEvent("e2", "2026-08-23T18:00:00Z", True, 0.9, 0.8, "CRITICAL", 85.0, 0, status="CONFIRMED")

        self.service.create_evidence("inc_ev_2", det_result, fire_event)
        self.service.create_evidence("inc_ev_2", det_result, fire_event)
        self.service.create_evidence("inc_other", det_result, fire_event)

        inc2_evidence = self.service.list_evidence_for_incident("inc_ev_2")
        self.assertEqual(len(inc2_evidence), 2)


if __name__ == "__main__":
    unittest.main()
