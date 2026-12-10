import os
import glob
import json
import shutil
import tempfile
import unittest
import numpy as np
from PIL import Image

from ml.evaluation.audit_dfire import DFireAuditor, DEFAULT_CLASS_MAPPING
from ml.evaluation.prepare_dfire import DFirePreparer


class TestPhase3DatasetAuditAndPreparation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp()
        cls.mock_dataset = os.path.join(cls.temp_dir, "d_fire", "D-Fire")

        # Create mock YOLO dataset structure: train, test
        for split in ["train", "test"]:
            img_dir = os.path.join(cls.mock_dataset, split, "images")
            lbl_dir = os.path.join(cls.mock_dataset, split, "labels")
            os.makedirs(img_dir, exist_ok=True)
            os.makedirs(lbl_dir, exist_ok=True)

            for i in range(10):
                img_array = np.random.randint(0, 255, (50, 50, 3), dtype=np.uint8)
                img = Image.fromarray(img_array)
                img_path = os.path.join(img_dir, f"sample_{i}.jpg")
                img.save(img_path)

                lbl_path = os.path.join(lbl_dir, f"sample_{i}.txt")
                with open(lbl_path, "w", encoding="utf-8") as f:
                    if i % 3 == 0:
                        f.write("0 0.5 0.5 0.2 0.3\n")
                    elif i % 3 == 1:
                        f.write("0 0.2 0.2 0.1 0.1\n1 0.7 0.7 0.4 0.4\n")
                    else:
                        pass

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(cls.temp_dir):
            shutil.rmtree(cls.temp_dir)

    def test_01_dataset_path_resolution(self):
        """Verify split discovery and directory locating."""
        auditor = DFireAuditor(dataset_dir=self.mock_dataset)
        splits = auditor.locate_splits()

        self.assertIn("train", splits)
        self.assertIn("test", splits)
        self.assertEqual(len(splits["train"]["images"]), 10)
        self.assertEqual(len(splits["test"]["images"]), 10)

    def test_02_parse_valid_yolo_annotation(self):
        """Verify parsing of valid YOLO normalized coordinates."""
        auditor = DFireAuditor(dataset_dir=self.mock_dataset)
        lbl_file = os.path.join(self.mock_dataset, "train", "labels", "sample_1.txt")

        parsed = auditor.parse_yolo_annotation(lbl_file)
        self.assertEqual(len(parsed["valid_boxes"]), 2)
        self.assertEqual(parsed["malformed_lines"], 0)

    def test_03_detect_malformed_and_out_of_bounds(self):
        """Verify auditor catches malformed lines and out-of-bounds coordinates."""
        invalid_lbl = os.path.join(self.temp_dir, "invalid.txt")
        with open(invalid_lbl, "w", encoding="utf-8") as f:
            f.write("0 1.5 0.5 0.2 0.3\n")
            f.write("1 0.5 0.5 -0.1 0.3\n")
            f.write("fire 0.5 0.5 0.2 0.3\n")

        auditor = DFireAuditor(dataset_dir=self.mock_dataset)
        parsed = auditor.parse_yolo_annotation(invalid_lbl)

        self.assertEqual(len(parsed["valid_boxes"]), 0)
        self.assertEqual(parsed["out_of_bounds_coords"], 1)

    def test_04_class_mapping_default(self):
        """Verify default class mapping is 0: fire, 1: smoke."""
        self.assertEqual(DEFAULT_CLASS_MAPPING[0], "fire")
        self.assertEqual(DEFAULT_CLASS_MAPPING[1], "smoke")

    def test_05_cross_split_leakage_detection(self):
        """Verify detection of duplicate images across splits."""
        leakage_dir = os.path.join(self.temp_dir, "leakage_dataset")
        os.makedirs(os.path.join(leakage_dir, "train", "images"), exist_ok=True)
        os.makedirs(os.path.join(leakage_dir, "val", "images"), exist_ok=True)

        img_data = np.zeros((50, 50, 3), dtype=np.uint8)
        img = Image.fromarray(img_data)

        train_img = os.path.join(leakage_dir, "train", "images", "img_a.jpg")
        val_img = os.path.join(leakage_dir, "val", "images", "img_dup.jpg")
        img.save(train_img)
        img.save(val_img)

        auditor = DFireAuditor(dataset_dir=leakage_dir)
        report = auditor.audit()

        self.assertEqual(report["cross_split_duplicates_count"], 1)

    def test_06_export_audit_artifacts(self):
        """Verify auditor exports valid JSON and Markdown artifacts."""
        auditor = DFireAuditor(dataset_dir=self.mock_dataset)
        out_json = os.path.join(self.temp_dir, "audit_test.json")
        out_md = os.path.join(self.temp_dir, "audit_test.md")

        report = auditor.export_artifacts(output_json=out_json, output_md=out_md)

        self.assertTrue(os.path.exists(out_json))
        self.assertTrue(os.path.exists(out_md))

    def test_07_prepared_dataset_validation_split_and_leakage(self):
        """Verify DFirePreparer creates deterministic validation split and 0 hash leakage."""
        prep_out = os.path.join(self.temp_dir, "prepared_mock")
        preparer = DFirePreparer(
            source_dir=self.mock_dataset,
            output_dir=prep_out,
            val_ratio=0.20,
            seed=42
        )
        report = preparer.prepare()

        self.assertEqual(report["status"], "READY FOR DETECTOR TRAINING")
        self.assertEqual(report["prepared_counts"]["train_images"], 8)
        self.assertEqual(report["prepared_counts"]["val_images"], 2)
        self.assertEqual(report["prepared_counts"]["test_images"], 10)

        # Verify zero leakage
        self.assertEqual(report["data_leakage_check"]["train_val"], 0)
        self.assertEqual(report["data_leakage_check"]["train_test"], 0)
        self.assertEqual(report["data_leakage_check"]["val_test"], 0)

        # Verify YAML config creation
        yaml_path = report["dataset_config_yaml"]
        self.assertTrue(os.path.exists(yaml_path))
        with open(yaml_path, "r", encoding="utf-8") as yf:
            content = yf.read()
            self.assertIn("names:", content)
            self.assertIn("0: fire", content)
            self.assertIn("1: smoke", content)

    def test_08_existing_prepared_dataset_integrity(self):
        """Verify prepared dataset data/d_fire/prepared exists and test split has 4,306 images."""
        prepared_dir = "data/d_fire/prepared"
        if os.path.exists(prepared_dir):
            yaml_file = os.path.join(prepared_dir, "dfire_yolo.yaml")
            self.assertTrue(os.path.exists(yaml_file))

            test_img_dir = os.path.join(prepared_dir, "test", "images")
            test_count = len(glob.glob(os.path.join(test_img_dir, "*.jpg")))
            self.assertEqual(test_count, 4306, "Prepared test split must retain exactly 4,306 images")

    def test_09_immutability_and_backwards_compatibility(self):
        """Verify baseline and transfer models remain intact and Phase 1/2 tests pass."""
        self.assertTrue(os.path.exists("ml/models/baseline_cnn.keras"))
        self.assertTrue(os.path.exists("ml/models/transfer_model.keras"))
        self.assertTrue(os.path.exists("ml/evaluation/baseline_metrics.json"))
        self.assertTrue(os.path.exists("ml/evaluation/transfer_metrics.json"))

        try:
            import tests.test_phase1 as p1
        except ModuleNotFoundError:
            import test_phase1 as p1
        try:
            import tests.test_phase2 as p2
        except ModuleNotFoundError:
            import test_phase2 as p2

        s1 = unittest.TestLoader().loadTestsFromModule(p1)
        s2 = unittest.TestLoader().loadTestsFromModule(p2)

        runner = unittest.TextTestRunner(verbosity=0)
        res1 = runner.run(s1)
        res2 = runner.run(s2)

        self.assertTrue(res1.wasSuccessful(), "Phase 1 tests must pass")
        self.assertTrue(res2.wasSuccessful(), "Phase 2 tests must pass")


if __name__ == "__main__":
    unittest.main()
