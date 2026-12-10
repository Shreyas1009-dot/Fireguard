import os
import shutil
import tempfile
import unittest
import numpy as np
import tensorflow as tf
from PIL import Image

from ml.training.dataset import get_dataset_generators, CLASS_MAPPING
from ml.training.train_baseline import build_baseline_cnn
from ml.inference.gradcam import BinaryGradCAM
from ml.inference.predict import FireDetector, PredictionResult


class TestPhase1Pipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dummy_image = np.random.randint(0, 255, (150, 150, 3), dtype=np.uint8)
        cls.model = build_baseline_cnn()

        # Create temporary dummy dataset split for rapid unit testing
        cls.temp_data_dir = tempfile.mkdtemp()
        cls.wildfire_dir = os.path.join(cls.temp_data_dir, "the_wildfire_dataset_2n_version")

        for split in ["train", "val", "test"]:
            for cls_name in ["fire", "nofire"]:
                cls_dir = os.path.join(cls.wildfire_dir, split, cls_name)
                os.makedirs(cls_dir, exist_ok=True)
                for i in range(2):
                    img = Image.fromarray(np.random.randint(0, 255, (150, 150, 3), dtype=np.uint8))
                    img.save(os.path.join(cls_dir, f"sample_{i}.jpg"))

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(cls.temp_data_dir):
            shutil.rmtree(cls.temp_data_dir)

    def test_01_cnn_architecture(self):
        """Verify baseline CNN topology matches exact specifications."""
        self.assertEqual(len(self.model.layers), 10)
        
        self.assertIsInstance(self.model.layers[0], tf.keras.layers.Conv2D)
        self.assertEqual(self.model.layers[0].filters, 32)
        
        self.assertIsInstance(self.model.layers[2], tf.keras.layers.Conv2D)
        self.assertEqual(self.model.layers[2].filters, 64)
        
        self.assertIsInstance(self.model.layers[4], tf.keras.layers.Conv2D)
        self.assertEqual(self.model.layers[4].filters, 128)
        
        self.assertIsInstance(self.model.layers[7], tf.keras.layers.Dense)
        self.assertEqual(self.model.layers[7].units, 512)
        
        self.assertIsInstance(self.model.layers[8], tf.keras.layers.Dropout)
        self.assertEqual(self.model.layers[8].rate, 0.5)

        self.assertIsInstance(self.model.layers[9], tf.keras.layers.Dense)
        self.assertEqual(self.model.layers[9].units, 1)

    def test_02_dataset_mapping_and_shuffle(self):
        """Verify dataset generators and test shuffle=False setting using synthetic dataset."""
        train_gen, val_gen, test_gen = get_dataset_generators(base_data_dir=self.wildfire_dir)
        self.assertEqual(train_gen.class_indices, CLASS_MAPPING)
        self.assertFalse(test_gen.shuffle, "Test generator must have shuffle=False")
        self.assertEqual(train_gen.samples, 4)
        self.assertEqual(val_gen.samples, 4)
        self.assertEqual(test_gen.samples, 4)

    def test_03_binary_gradcam(self):
        """Verify Grad-CAM heatmap generation for binary sigmoid model."""
        gradcam = BinaryGradCAM(self.model, layer_name="conv2d_2")
        img_tensor = np.expand_dims(self.dummy_image.astype(np.float32) / 255.0, axis=0)
        
        heatmap = gradcam.generate_heatmap(img_tensor, target_class_idx=0)
        self.assertEqual(heatmap.shape, (34, 34))  # Feature map spatial size of conv2d_2 layer
        self.assertTrue(np.all(heatmap >= 0.0) and np.all(heatmap <= 1.0))

        overlay = gradcam.overlay_heatmap(self.dummy_image, heatmap)
        self.assertEqual(overlay.shape, (150, 150, 3))
        self.assertEqual(overlay.dtype, np.uint8)

    def test_04_inference_detector_structure(self):
        """Verify FireDetector class inference returns structured PredictionResult."""
        temp_model_path = os.path.join(self.temp_data_dir, "temp_model.keras")
        self.model.save(temp_model_path)

        detector = FireDetector(model_path=temp_model_path)
        result = detector.predict(self.dummy_image, generate_gradcam=True)

        self.assertIsInstance(result, PredictionResult)
        self.assertIn(result.class_name, ["fire", "nofire"])
        self.assertIn(result.class_index, [0, 1])
        self.assertTrue(0.0 <= result.confidence <= 1.0)
        self.assertTrue(0.0 <= result.raw_sigmoid <= 1.0)
        
        # Verify confidence matches P(predicted_class)
        if result.class_name == "nofire":
            self.assertAlmostEqual(result.confidence, result.raw_sigmoid, places=5)
        else:
            self.assertAlmostEqual(result.confidence, 1.0 - result.raw_sigmoid, places=5)

        self.assertIsNotNone(result.heatmap_array)
        self.assertEqual(result.heatmap_array.shape, (150, 150, 3))


if __name__ == "__main__":
    unittest.main()
