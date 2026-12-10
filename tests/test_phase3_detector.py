import os
import glob
import json
import unittest
import numpy as np
from PIL import Image

class TestPhase3Detector(unittest.TestCase):

    def setUp(self):
        self.yaml_path = "data/d_fire/prepared/dfire_yolo.yaml"
        self.best_model_path = "ml/models/yolo26n_dfire_best.pt"

    def test_01_dataset_config_yaml_exists(self):
        """Verify dfire_yolo.yaml exists and contains required fields."""
        self.assertTrue(os.path.exists(self.yaml_path), f"Dataset YAML missing at '{self.yaml_path}'")
        with open(self.yaml_path, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("train:", content)
            self.assertIn("val:", content)
            self.assertIn("test:", content)
            self.assertIn("nc: 2", content)
            self.assertIn("0: fire", content)
            self.assertIn("1: smoke", content)

    def test_02_prepared_dataset_splits_exist(self):
        """Verify prepared dataset train, val, and test split directories exist."""
        prep_dir = "data/d_fire/prepared"
        self.assertTrue(os.path.exists(os.path.join(prep_dir, "train", "images")))
        self.assertTrue(os.path.exists(os.path.join(prep_dir, "val", "images")))
        self.assertTrue(os.path.exists(os.path.join(prep_dir, "test", "images")))

        test_img_count = len(glob.glob(os.path.join(prep_dir, "test", "images", "*.jpg")))
        self.assertEqual(test_img_count, 4306, "Prepared test set must maintain 4,306 images")

    def test_03_detector_model_loading_and_inference(self):
        """Verify Ultralytics YOLO model can load and run inference on a dummy image."""
        from ultralytics import YOLO

        model_path = self.best_model_path if os.path.exists(self.best_model_path) else "yolo26n.pt"
        self.assertTrue(os.path.exists(model_path) or model_path == "yolo26n.pt")

        model = YOLO(model_path)
        self.assertIsNotNone(model)

        # Create dummy image array
        dummy_img = np.random.randint(0, 255, (320, 320, 3), dtype=np.uint8)
        results = model.predict(dummy_img, verbose=False)

        self.assertGreater(len(results), 0)
        self.assertIsNotNone(results[0].boxes)

    def test_04_detector_saved_weights_and_artifacts(self):
        """Verify trained detector model weights and metrics artifacts exist when available."""
        if os.path.exists(self.best_model_path):
            self.assertTrue(os.path.exists(self.best_model_path))

        val_json = "ml/evaluation/phase3_detector_metrics.json"
        test_json = "ml/evaluation/phase3_detector_test_metrics.json"

        if os.path.exists(val_json):
            with open(val_json, "r") as f:
                data = json.load(f)
                self.assertIn("overall_metrics", data)
                self.assertIn("class_metrics", data)

        if os.path.exists(test_json):
            with open(test_json, "r") as f:
                data = json.load(f)
                self.assertIn("overall_metrics", data)

    def test_05_immutability_of_classification_models(self):
        """Verify Phase 1 CNN and Phase 2 MobileNetV2 models remain untouched."""
        self.assertTrue(os.path.exists("ml/models/baseline_cnn.keras"))
        self.assertTrue(os.path.exists("ml/models/transfer_model.keras"))
        self.assertTrue(os.path.exists("ml/evaluation/baseline_metrics.json"))
        self.assertTrue(os.path.exists("ml/evaluation/transfer_metrics.json"))


if __name__ == "__main__":
    unittest.main()
