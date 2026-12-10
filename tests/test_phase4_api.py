"""FIREGUARD AI - Phase 4.8 Backend API Unit Tests

Tests FastAPI REST endpoints: health check, detect, analyze, incidents CRUD,
status updates, validation error handling (400/404), and alerts.
"""

import unittest
from fastapi.testclient import TestClient

from ml.inference.pipeline import InferencePipeline
from ml.inference.schemas import Detection
from ml.api.main import create_app


class TestPhase4API(unittest.TestCase):

    def setUp(self):
        """Initialize isolated test app and client with mock detector."""
        self.pipeline = InferencePipeline(use_mock=True, required_consecutive=1)
        mock_dets = [
            Detection(class_id=0, class_name="fire", confidence=0.88, x1=10, y1=10, x2=100, y2=100)
        ]
        self.pipeline.detector.set_mock_detections(mock_dets)

        self.app = create_app(pipeline=self.pipeline)
        self.client = TestClient(self.app)

    def test_01_health_check(self):
        """Verify GET /api/health endpoint."""
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "HEALTHY")
        self.assertTrue(data["mock_mode"])

    def test_02_detect_endpoint(self):
        """Verify POST /api/detect endpoint."""
        res = self.client.post("/api/detect", json={"conf_threshold": 0.25})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("detections", data)
        self.assertEqual(len(data["detections"]), 1)

    def test_03_analyze_and_incident_lifecycle_api(self):
        """Verify POST /api/analyze, incident listing, and status updates via API."""
        # 1. Post analysis request
        analyze_res = self.client.post("/api/analyze", json={
            "image_ref": "test_cam_01.jpg",
            "latitude": 37.5,
            "longitude": -122.0,
            "location_name": "Test Forest Sector"
        })
        self.assertEqual(analyze_res.status_code, 200)
        a_data = analyze_res.json()
        self.assertTrue(a_data["fire_detected"])
        self.assertIsNotNone(a_data["incident"])
        inc_id = a_data["incident"]["incident_id"]

        # 2. Get Incident details
        inc_res = self.client.get(f"/api/incidents/{inc_id}")
        self.assertEqual(inc_res.status_code, 200)
        self.assertEqual(inc_res.json()["incident_id"], inc_id)

        # 3. Legal status transition PATCH /api/incidents/{id}/status -> ACKNOWLEDGED
        patch_res = self.client.patch(
            f"/api/incidents/{inc_id}/status",
            json={"new_status": "ACKNOWLEDGED", "notes": "Acknowledged by team"}
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.json()["status"], "ACKNOWLEDGED")

        # 4. Illegal status transition PATCH -> DETECTED (expect 400 Bad Request)
        bad_patch = self.client.patch(
            f"/api/incidents/{inc_id}/status",
            json={"new_status": "DETECTED"}
        )
        self.assertEqual(bad_patch.status_code, 400)
        self.assertIn("Illegal status transition", bad_patch.json()["detail"])

    def test_04_missing_incident_404(self):
        """Verify GET /api/incidents/{id} returns 404 for invalid ID."""
        res = self.client.get("/api/incidents/inc_non_existent")
        self.assertEqual(res.status_code, 404)

    def test_05_malformed_coordinates_400(self):
        """Verify POST /api/analyze returns 400 Bad Request for malformed latitude."""
        res = self.client.post("/api/analyze", json={"latitude": 150.0, "longitude": -122.0})
        self.assertEqual(res.status_code, 400)
        self.assertIn("Invalid latitude", res.json()["detail"])


if __name__ == "__main__":
    unittest.main()
