"""FIREGUARD AI - Phase 5.2 Real API & YOLO Integration Unit Tests

Validates POST /api/detect and POST /api/analyze with real image upload,
class mapping enforcement, error handling, and response schema.
"""

import io
import os
import unittest
import numpy as np
from PIL import Image

from fastapi.testclient import TestClient
from ml.api.main import create_app
from ml.inference.pipeline import InferencePipeline


class TestPhase5RealAPI(unittest.TestCase):
    """Test suite for Phase 5.2 FastAPI endpoints with real model pipeline."""

    @classmethod
    def setUpClass(cls):
        # Initialize pipeline using real YOLO26n checkpoint if present, or mock
        ckpt_path = "ml/models/yolo26n_dfire_best.pt"
        use_mock = not os.path.exists(ckpt_path)
        cls.pipeline = InferencePipeline(use_mock=use_mock)
        cls.app = create_app(pipeline=cls.pipeline)
        cls.client = TestClient(cls.app)

        # Create a sample test image (red box to trigger fire detection if mock, or test image bytes)
        img = Image.new("RGB", (640, 640), color=(255, 0, 0))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="JPEG")
        cls.sample_img_bytes = img_bytes.getvalue()

    def test_01_health_check_endpoint(self):
        """Verify GET /api/health returns model specs and status."""
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "HEALTHY")
        self.assertEqual(data["model_name"], "YOLO26n")
        self.assertIn("fire", data["classes"])
        self.assertIn("smoke", data["classes"])

    def test_02_detect_multipart_upload(self):
        """Verify POST /api/detect accepts multipart image upload."""
        response = self.client.post(
            "/api/detect",
            files={"file": ("test_fire.jpg", self.sample_img_bytes, "image/jpeg")},
            data={"conf_threshold": "0.25"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("detections", data)
        self.assertIn("inference_time_ms", data)
        self.assertIn("image_dimensions", data)
        self.assertIsInstance(data["detections"], list)

    def test_03_analyze_multipart_upload(self):
        """Verify POST /api/analyze runs full pipeline on uploaded image."""
        response = self.client.post(
            "/api/analyze",
            files={"file": ("test_fire.jpg", self.sample_img_bytes, "image/jpeg")},
            data={
                "conf_threshold": "0.25",
                "latitude": "44.2814",
                "longitude": "-121.6345",
                "location_name": "Black Butte Ridge"
            }
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("fire_detected", data)
        self.assertIn("status", data)
        self.assertIn("risk_score", data)
        self.assertIn("severity", data)
        self.assertIn("detection_result", data)
        self.assertIn("temporal", data)
        self.assertIn("model_info", data)

    def test_04_analyze_sample_image_ref(self):
        """Verify POST /api/analyze accepts sample image filename reference."""
        response = self.client.post(
            "/api/analyze",
            json={
                "image_ref": "AoF01030.jpg",
                "conf_threshold": 0.25,
                "location_name": "Metolius Basin"
            }
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("fire_detected", data)
        self.assertIn("detection_result", data)

    def test_05_invalid_image_file_handling(self):
        """Verify POST /api/detect rejects corrupted or invalid file data safely."""
        invalid_bytes = b"this is not an image file"
        response = self.client.post(
            "/api/detect",
            files={"file": ("bad_file.txt", invalid_bytes, "text/plain")}
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn("detail", data)

    def test_06_class_mapping_validity(self):
        """Verify detections contain only valid class IDs (0=fire, 1=smoke)."""
        response = self.client.post(
            "/api/detect",
            files={"file": ("test_fire.jpg", self.sample_img_bytes, "image/jpeg")}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        for det in data["detections"]:
            self.assertIn(det["class_id"], [0, 1])
            self.assertIn(det["class_name"], ["fire", "smoke"])


if __name__ == "__main__":
    unittest.main()
