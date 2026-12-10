"""FIREGUARD AI - Phase 6 API Tests

Tests all new Phase 6 API endpoints including observations, source registry,
health, and incident creation from observations.
"""

import unittest
from fastapi.testclient import TestClient

from ml.inference.pipeline import InferencePipeline
from ml.inference.schemas import Detection
from ml.api.main import create_app


class TestPhase6API(unittest.TestCase):

    def setUp(self):
        self.pipeline = InferencePipeline(use_mock=True, required_consecutive=1)
        mock_dets = [
            Detection(class_id=0, class_name="fire", confidence=0.88, x1=10, y1=10, x2=100, y2=100)
        ]
        self.pipeline.detector.set_mock_detections(mock_dets)
        self.app = create_app(pipeline=self.pipeline, use_mock=True)
        self.client = TestClient(self.app)

    def test_health_endpoint(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "HEALTHY")
        self.assertIn("version", data)
        self.assertIn("firms_configured", data)

    def test_detailed_health(self):
        res = self.client.get("/api/health/detailed")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("fireguard_app", data)
        self.assertIn("nasa_firms", data)
        self.assertIn("yolo_model", data)

    def test_system_config_no_secrets(self):
        res = self.client.get("/api/system/config")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        # Must NOT contain any secrets
        data_str = str(data)
        self.assertNotIn("MAP_KEY", data_str)
        self.assertNotIn("AUTH_TOKEN", data_str)
        self.assertIn("version", data)

    def test_observations_endpoint(self):
        res = self.client.get("/api/observations")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("observations", data)
        self.assertIn("is_configured", data)

    def test_observation_not_found(self):
        res = self.client.get("/api/observations/nonexistent")
        self.assertEqual(res.status_code, 404)

    def test_sources_endpoint(self):
        res = self.client.get("/api/sources")
        self.assertEqual(res.status_code, 200)
        self.assertIsInstance(res.json(), list)

    def test_source_not_found(self):
        res = self.client.get("/api/sources/nonexistent")
        self.assertEqual(res.status_code, 404)

    def test_incidents_still_work(self):
        """Verify Phase 4/5 incident endpoints are preserved."""
        res = self.client.get("/api/incidents")
        self.assertEqual(res.status_code, 200)

    def test_analyze_still_works(self):
        """Verify Phase 4/5 analyze endpoint is preserved."""
        res = self.client.post("/api/analyze", json={"conf_threshold": 0.25})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("fire_detected", data)

    def test_alerts_endpoint(self):
        res = self.client.get("/api/alerts")
        self.assertEqual(res.status_code, 200)

    def test_alert_not_found(self):
        res = self.client.get("/api/alerts/nonexistent")
        self.assertEqual(res.status_code, 404)

    def test_evidence_endpoint(self):
        res = self.client.get("/api/evidence")
        self.assertEqual(res.status_code, 200)

    def test_create_incident_from_observation_not_found(self):
        res = self.client.post(
            "/api/incidents/from-observation",
            json={"observation_id": "nonexistent"}
        )
        self.assertEqual(res.status_code, 404)

    def test_regions_endpoint(self):
        res = self.client.get("/api/regions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("regions", data)
        self.assertIn("default_region", data)
        self.assertEqual(data["default_region"], "GLOBAL")
        region_ids = [r["id"] for r in data["regions"]]
        self.assertIn("GLOBAL", region_ids)
        self.assertIn("UNITED_STATES", region_ids)
        self.assertIn("OREGON_DESCHUTES", region_ids)
        self.assertIn("CUSTOM", region_ids)


if __name__ == "__main__":
    unittest.main()
