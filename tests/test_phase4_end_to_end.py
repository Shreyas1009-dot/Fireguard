"""FIREGUARD AI - Phase 4.9 End-to-End System Integration Test Suite

Tests complete simulated pipeline flow:
Input frame -> Mock Detector -> DetectionResult -> TemporalVerifier -> Confirmed Fire ->
RiskEngine -> FireEvent -> IncidentManager -> EvidenceService -> AlertService -> API.
"""

import unittest
import numpy as np
from fastapi.testclient import TestClient

from ml.inference.schemas import Detection
from ml.inference.pipeline import InferencePipeline
from ml.incidents.repository import IncidentRepository
from ml.incidents.manager import IncidentManager
from ml.incidents.schemas import STATUS_VERIFIED, STATUS_ACKNOWLEDGED, STATUS_RESPONDING, STATUS_RESOLVED
from ml.alerts.service import AlertService
from ml.alerts.channels import InMemoryLogChannel
from ml.evidence.service import EvidenceService
from ml.geospatial.schemas import GeoLocation
from ml.geospatial.zones import ZoneManager
from ml.api.main import create_app


class TestPhase4EndToEnd(unittest.TestCase):

    def setUp(self):
        """Setup isolated test components with in-memory SQLite and mock detector."""
        self.pipeline = InferencePipeline(
            use_mock=True,
            required_consecutive=3,
            fire_confidence_threshold=0.50
        )
        
        self.repository = IncidentRepository(db_path=":memory:")
        self.incident_manager = IncidentManager(repository=self.repository)
        self.alert_channel = InMemoryLogChannel()
        self.alert_service = AlertService(channel=self.alert_channel)
        self.evidence_service = EvidenceService()
        self.zone_manager = ZoneManager()

        self.app = create_app(
            pipeline=self.pipeline,
            incident_manager=self.incident_manager,
            alert_service=self.alert_service,
            evidence_service=self.evidence_service
        )
        self.client = TestClient(self.app)

    def test_01_complete_end_to_end_fire_emergency_flow(self):
        """Comprehensive verification of 13 end-to-end integration requirements."""
        # Mock high-confidence fire & smoke detections
        mock_fire = Detection(
            class_id=0, class_name="fire", confidence=0.88,
            x1=100.0, y1=100.0, x2=300.0, y2=300.0
        )
        mock_smoke = Detection(
            class_id=1, class_name="smoke", confidence=0.75,
            x1=50.0, y1=50.0, x2=400.0, y2=400.0
        )
        self.pipeline.detector.set_mock_detections([mock_fire, mock_smoke])

        dummy_img = np.zeros((640, 640, 3), dtype=np.uint8)

        # -------------------------------------------------------------
        # Requirement 1: Fire NOT immediately confirmed after frame 1
        # -------------------------------------------------------------
        out1 = self.pipeline.process_frame(dummy_img, location="North Sector")
        self.assertEqual(out1.temporal_state.consecutive_fire_frames, 1)
        self.assertFalse(out1.temporal_state.is_confirmed)
        self.assertEqual(out1.fire_event.status, "UNCONFIRMED")

        # Frame 2 -> consecutive = 2, still unconfirmed
        out2 = self.pipeline.process_frame(dummy_img, location="North Sector")
        self.assertEqual(out2.temporal_state.consecutive_fire_frames, 2)
        self.assertFalse(out2.temporal_state.is_confirmed)

        # -------------------------------------------------------------
        # Requirement 2: Fire CONFIRMED after required consecutive frames (3)
        # -------------------------------------------------------------
        out3 = self.pipeline.process_frame(dummy_img, location="North Sector")
        self.assertEqual(out3.temporal_state.consecutive_fire_frames, 3)
        self.assertTrue(out3.temporal_state.is_confirmed)
        self.assertEqual(out3.fire_event.status, "CONFIRMED")

        # -------------------------------------------------------------
        # Requirement 4 & 5: Deterministic risk score (0-100) & severity
        # -------------------------------------------------------------
        self.assertGreaterEqual(out3.fire_event.risk_score, 0.0)
        self.assertLessEqual(out3.fire_event.risk_score, 100.0)
        self.assertIn(out3.fire_event.severity, ["HIGH", "CRITICAL"])

        # -------------------------------------------------------------
        # Requirement 3 & 6: Incident creation & evidence linkage
        # -------------------------------------------------------------
        evidence = self.evidence_service.create_evidence(
            incident_id="pending",
            detection_result=out3.detection_result,
            fire_event=out3.fire_event,
            image_ref="sector_north_cam01.jpg"
        )
        self.assertIsNotNone(evidence)
        self.assertEqual(len(evidence.bounding_boxes), 2)

        incident = self.incident_manager.create_from_fire_event(
            fire_event=out3.fire_event,
            evidence_id=evidence.evidence_id
        )
        self.assertIsNotNone(incident)
        self.assertEqual(incident.status, STATUS_VERIFIED)
        self.assertIn(evidence.evidence_id, incident.evidence_references)

        # -------------------------------------------------------------
        # Requirement 7: Alert generation for CRITICAL/HIGH severity
        # -------------------------------------------------------------
        alerts = self.alert_service.process_incident_alert(incident)
        self.assertEqual(len(alerts), 3)  # Authorities, Firefighters, Residents

        # Requirement 13: Demo alerts only, no real external notifications
        for alt in alerts:
            self.assertTrue(alt.is_demo)
            self.assertEqual(alt.status, "RECORDED")

        # -------------------------------------------------------------
        # Requirement 8: Duplicate alert suppression
        # -------------------------------------------------------------
        dup_alerts = self.alert_service.process_incident_alert(incident)
        self.assertEqual(len(dup_alerts), 0)

        # -------------------------------------------------------------
        # Requirement 9: Incident lifecycle & rejection of illegal status transition
        # -------------------------------------------------------------
        inc_ack = self.incident_manager.update_status(incident.incident_id, STATUS_ACKNOWLEDGED)
        self.assertEqual(inc_ack.status, STATUS_ACKNOWLEDGED)

        inc_resp = self.incident_manager.update_status(incident.incident_id, STATUS_RESPONDING)
        self.assertEqual(inc_resp.status, STATUS_RESPONDING)

        inc_res = self.incident_manager.update_status(incident.incident_id, STATUS_RESOLVED)
        self.assertEqual(inc_res.status, STATUS_RESOLVED)

        # Rejection of illegal transition out of RESOLVED
        with self.assertRaises(ValueError):
            self.incident_manager.update_status(incident.incident_id, STATUS_ACKNOWLEDGED)

        # -------------------------------------------------------------
        # Requirement 10, 11 & 12: API Response & Location Preservation/Null Safety
        # -------------------------------------------------------------
        # API request with coordinates -> location preserved
        api_res = self.client.post("/api/analyze", json={
            "image_ref": "gps_cam_01.jpg",
            "latitude": 37.5,
            "longitude": -122.0,
            "location_name": "North Canopy"
        })
        self.assertEqual(api_res.status_code, 200)
        res_json = api_res.json()
        self.assertTrue(res_json["fire_detected"])
        self.assertIsNotNone(res_json["geospatial"])
        self.assertEqual(res_json["geospatial"]["latitude"], 37.5)

        # API request without coordinates -> null location handled without inventing GPS
        null_res = self.client.post("/api/analyze", json={
            "image_ref": "no_gps_cam.jpg"
        })
        self.assertEqual(null_res.status_code, 200)
        null_json = null_res.json()
        self.assertIsNone(null_json["geospatial"])


if __name__ == "__main__":
    unittest.main()
