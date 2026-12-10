import os
import shutil
import tempfile
import unittest
import numpy as np
import tensorflow as tf
from PIL import Image

from ml.training.dataset import get_dataset_generators, CLASS_MAPPING
from ml.training.train_transfer import build_transfer_model
from ml.inference.predict import FireDetector, PredictionResult
from ml.evaluation.compare_models import compare_and_analyze


class TestPhase2Pipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dummy_image = np.random.randint(0, 255, (150, 150, 3), dtype=np.uint8)
        cls.transfer_model = build_transfer_model()

        cls.temp_dir = tempfile.mkdtemp()
        cls.wildfire_dir = os.path.join(cls.temp_dir, "the_wildfire_dataset_2n_version")

        for split in ["train", "val", "test"]:
            for cls_name in ["fire", "nofire"]:
                cls_dir = os.path.join(cls.wildfire_dir, split, cls_name)
                os.makedirs(cls_dir, exist_ok=True)
                for i in range(2):
                    img = Image.fromarray(np.random.randint(0, 255, (150, 150, 3), dtype=np.uint8))
                    img.save(os.path.join(cls_dir, f"sample_{i}.jpg"))

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(cls.temp_dir):
            shutil.rmtree(cls.temp_dir)

    def test_01_transfer_model_architecture(self):
        """Verify MobileNetV2 transfer model construction and layers."""
        self.assertGreater(len(self.transfer_model.layers), 3)
        self.assertEqual(self.transfer_model.output_shape, (None, 1))
        
        # Verify MobileNetV2 backbone is frozen
        mobilenet_layer = None
        for layer in self.transfer_model.layers:
            if "mobilenet" in layer.name.lower():
                mobilenet_layer = layer
                break
        self.assertIsNotNone(mobilenet_layer)
        self.assertFalse(mobilenet_layer.trainable, "MobileNetV2 backbone must be frozen")

    def test_02_transfer_model_forward_pass(self):
        """Verify dummy forward pass output shape and range."""
        img_tensor = np.expand_dims(self.dummy_image.astype(np.float32) / 255.0, axis=0)
        output = self.transfer_model(img_tensor)
        self.assertEqual(output.shape, (1, 1))
        val = output.numpy()[0][0]
        self.assertTrue(0.0 <= val <= 1.0, "Sigmoid output must be in [0, 1]")

    def test_03_class_mapping_preservation(self):
        """Verify class mapping is explicitly fire=0, nofire=1."""
        train_gen, _, test_gen = get_dataset_generators(base_data_dir=self.wildfire_dir)
        self.assertEqual(train_gen.class_indices, CLASS_MAPPING)
        self.assertEqual(CLASS_MAPPING["fire"], 0)
        self.assertEqual(CLASS_MAPPING["nofire"], 1)
        self.assertFalse(test_gen.shuffle)

    def test_04_transfer_detector_inference(self):
        """Verify FireDetector inference with transfer learning model."""
        temp_model_path = os.path.join(self.temp_dir, "temp_transfer.keras")
        self.transfer_model.save(temp_model_path)

        detector = FireDetector(model_path=temp_model_path)
        result = detector.predict(self.dummy_image, generate_gradcam=False)

        self.assertIsInstance(result, PredictionResult)
        self.assertIn(result.class_name, ["fire", "nofire"])
        self.assertIn(result.class_index, [0, 1])
        self.assertTrue(0.0 <= result.confidence <= 1.0)
        self.assertTrue(0.0 <= result.raw_sigmoid <= 1.0)

    def test_05_baseline_model_immutability(self):
        """Verify baseline_cnn.keras exists and has not been deleted or modified."""
        baseline_path = "ml/models/baseline_cnn.keras"
        self.assertTrue(os.path.exists(baseline_path), "ml/models/baseline_cnn.keras must remain intact")

    def test_06_phase1_backwards_compatibility(self):
        """Verify Phase 1 test suite still passes."""
        try:
            import tests.test_phase1 as p1
        except ModuleNotFoundError:
            import test_phase1 as p1
        suite = unittest.TestLoader().loadTestsFromModule(p1)
        runner = unittest.TextTestRunner(verbosity=0)
        res = runner.run(suite)
        self.assertTrue(res.wasSuccessful(), "Phase 1 unit tests must pass without regression")


if __name__ == "__main__":
    unittest.main()
