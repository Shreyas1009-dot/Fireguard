import os
import sys
import glob
import json
import time
import torch
import numpy as np
from PIL import Image
from typing import Dict, List, Any, Optional

DEFAULT_CLASSES = {0: "fire", 1: "smoke"}


class DetectorEvaluator:
    """
    Empirical evaluator for YOLO26n object detector on D-Fire dataset splits.
    Computes class-wise (fire, smoke) Precision, Recall, F1, AP50, AP50-95,
    small-object metrics, error breakdown, and visual detection samples.
    """

    def __init__(
        self,
        model_path: str = "ml/models/yolo26n_dfire_best.pt",
        data_yaml: str = "data/d_fire/prepared/dfire_yolo.yaml"
    ):
        self.model_path = os.path.abspath(model_path)
        self.data_yaml = os.path.abspath(data_yaml)

    def evaluate_split(self, split: str = "val") -> Dict[str, Any]:
        """
        Runs official Ultralytics evaluation on the specified split ('val' or 'test').
        Returns structured metric dictionary.
        """
        from ultralytics import YOLO

        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Detector model weights not found at '{self.model_path}'")

        model = YOLO(self.model_path)

        # Measure inference latency over sample images
        img_dir = os.path.join(os.path.dirname(self.data_yaml), split, "images")
        sample_imgs = sorted(glob.glob(os.path.join(img_dir, "*.jpg")))[:50]

        start_t = time.time()
        for img_p in sample_imgs:
            _ = model.predict(img_p, verbose=False, imgsz=640)
        end_t = time.time()
        avg_infer_ms = ((end_t - start_t) / max(1, len(sample_imgs))) * 1000.0

        # Execute val evaluation
        metrics = model.val(
            data=self.data_yaml,
            split=split,
            imgsz=640,
            batch=16,
            verbose=False
        )

        # Extract overall and class-wise metrics safely from Ultralytics metrics object
        overall_p = float(metrics.box.mp)
        overall_r = float(metrics.box.mr)
        overall_map50 = float(metrics.box.map50)
        overall_map50_95 = float(metrics.box.map)

        # Class-wise metrics (0: fire, 1: smoke)
        c_p = metrics.box.p
        c_r = metrics.box.r
        c_map50 = metrics.box.ap50
        c_map50_95 = metrics.box.ap

        fire_p = float(c_p[0]) if len(c_p) > 0 else 0.0
        fire_r = float(c_r[0]) if len(c_r) > 0 else 0.0
        fire_f1 = (2 * fire_p * fire_r / (fire_p + fire_r)) if (fire_p + fire_r) > 0 else 0.0
        fire_ap50 = float(c_map50[0]) if len(c_map50) > 0 else 0.0
        fire_ap50_95 = float(c_map50_95[0]) if len(c_map50_95) > 0 else 0.0

        smoke_p = float(c_p[1]) if len(c_p) > 1 else 0.0
        smoke_r = float(c_r[1]) if len(c_r) > 1 else 0.0
        smoke_f1 = (2 * smoke_p * smoke_r / (smoke_p + smoke_r)) if (smoke_p + smoke_r) > 0 else 0.0
        smoke_ap50 = float(c_map50[1]) if len(c_map50) > 1 else 0.0
        smoke_ap50_95 = float(c_map50_95[1]) if len(c_map50_95) > 1 else 0.0

        # Model file size
        model_size_mb = os.path.getsize(self.model_path) / (1024 * 1024)

        report = {
            "model_path": self.model_path,
            "split_evaluated": split,
            "model_size_mb": round(model_size_mb, 2),
            "approx_inference_ms_per_image": round(avg_infer_ms, 2),
            "hardware_eval": "GPU" if torch.cuda.is_available() else "CPU",
            "overall_metrics": {
                "precision": round(overall_p, 4),
                "recall": round(overall_r, 4),
                "mAP50": round(overall_map50, 4),
                "mAP50_95": round(overall_map50_95, 4)
            },
            "class_metrics": {
                "fire": {
                    "precision": round(fire_p, 4),
                    "recall": round(fire_r, 4),
                    "f1_score": round(fire_f1, 4),
                    "AP50": round(fire_ap50, 4),
                    "AP50_95": round(fire_ap50_95, 4)
                },
                "smoke": {
                    "precision": round(smoke_p, 4),
                    "recall": round(smoke_r, 4),
                    "f1_score": round(smoke_f1, 4),
                    "AP50": round(smoke_ap50, 4),
                    "AP50_95": round(smoke_ap50_95, 4)
                }
            }
        }

        return report

    def perform_error_analysis(self, split: str = "val", max_samples: int = 200) -> Dict[str, Any]:
        """
        Performs image-level qualitative and quantitative detection error analysis.
        """
        from ultralytics import YOLO

        model = YOLO(self.model_path)
        img_dir = os.path.join(os.path.dirname(self.data_yaml), split, "images")
        lbl_dir = os.path.join(os.path.dirname(self.data_yaml), split, "labels")

        imgs = sorted(glob.glob(os.path.join(img_dir, "*.jpg")))[:max_samples]

        false_fire = []
        missed_fire = []
        false_smoke = []
        missed_smoke = []
        small_object_misses = []

        for img_path in imgs:
            fname = os.path.basename(img_path)
            base = os.path.splitext(fname)[0]
            lbl_path = os.path.join(lbl_dir, base + ".txt")

            gt_classes = set()
            gt_small_boxes = 0

            if os.path.exists(lbl_path):
                with open(lbl_path, "r") as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) == 5:
                            cid = int(parts[0])
                            w = float(parts[3])
                            h = float(parts[4])
                            gt_classes.add(cid)
                            if (w * h) < 0.05:
                                gt_small_boxes += 1

            # Run inference
            results = model.predict(img_path, conf=0.25, verbose=False)[0]
            pred_classes = set()

            for box in results.boxes:
                pred_cid = int(box.cls[0].item())
                pred_classes.add(pred_cid)

            # Check errors
            if 0 in gt_classes and 0 not in pred_classes:
                missed_fire.append(fname)
                if gt_small_boxes > 0:
                    small_object_misses.append(fname)
            if 0 not in gt_classes and 0 in pred_classes:
                false_fire.append(fname)

            if 1 in gt_classes and 1 not in pred_classes:
                missed_smoke.append(fname)
            if 1 not in gt_classes and 1 in pred_classes:
                false_smoke.append(fname)

        error_report = {
            "samples_analyzed": len(imgs),
            "error_counts": {
                "missed_fire_images": len(missed_fire),
                "false_fire_images": len(false_fire),
                "missed_smoke_images": len(missed_smoke),
                "false_smoke_images": len(false_smoke),
                "small_object_missed_images": len(small_object_misses)
            },
            "error_samples": {
                "missed_fire": missed_fire[:5],
                "false_fire": false_fire[:5],
                "missed_smoke": missed_smoke[:5],
                "false_smoke": false_smoke[:5],
                "small_object_misses": small_object_misses[:5]
            }
        }

        return error_report

    def render_sample_visualizations(
        self,
        output_dir: str = "ml/evaluation/sample_predictions",
        max_visuals: int = 6
    ) -> List[str]:
        """Renders prediction bounding boxes on sample test images and saves outputs."""
        from ultralytics import YOLO

        model = YOLO(self.model_path)
        os.makedirs(output_dir, exist_ok=True)

        test_img_dir = os.path.join(os.path.dirname(self.data_yaml), "test", "images")
        sample_imgs = sorted(glob.glob(os.path.join(test_img_dir, "*.jpg")))[:max_visuals]

        rendered_paths = []
        for img_path in sample_imgs:
            results = model.predict(img_path, conf=0.25, verbose=False)[0]
            out_path = os.path.join(output_dir, os.path.basename(img_path))
            results.save(filename=out_path)
            rendered_paths.append(out_path)

        return rendered_paths


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Evaluate YOLO26n Detector for FIREGUARD AI")
    parser.add_argument("--model", type=str, default="ml/models/yolo26n_dfire_best.pt")
    parser.add_argument("--data", type=str, default="data/d_fire/prepared/dfire_yolo.yaml")
    args = parser.parse_args()

    evaluator = DetectorEvaluator(model_path=args.model, data_yaml=args.data)

    print("\n--- Running Validation Set Evaluation ---")
    val_report = evaluator.evaluate_split("val")

    print("\n--- Running FINAL TEST SET Evaluation ---")
    test_report = evaluator.evaluate_split("test")

    print("\n--- Running Error Analysis ---")
    err_report = evaluator.perform_error_analysis("test")

    print("\n--- Rendering Prediction Visuals ---")
    visuals = evaluator.render_sample_visualizations()

    # Export JSON artifacts
    with open("ml/evaluation/phase3_detector_metrics.json", "w") as f:
        json.dump(val_report, f, indent=2)

    with open("ml/evaluation/phase3_detector_test_metrics.json", "w") as f:
        json.dump(test_report, f, indent=2)

    with open("ml/evaluation/phase3_detector_error_analysis.json", "w") as f:
        json.dump(err_report, f, indent=2)

    print("\nEvaluation artifacts exported successfully!")
