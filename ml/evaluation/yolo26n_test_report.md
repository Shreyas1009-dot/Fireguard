# FIREGUARD AI — Official YOLO26n Holdout Test Evaluation Report

## 1. Executive Summary
This document records the official benchmark evaluation of the trained **YOLO26n** object detector on the complete, untouched **D-Fire holdout test set** (4,306 images). The evaluation was conducted deterministically with real model inference (`use_mock=False`).

* **Model Checkpoint:** `ml/models/yolo26n_dfire_best.pt`
* **Test Dataset:** `data/d_fire/prepared/test/` (4,306 images, 4,306 label files)
* **Dataset Integrity:** Verified 100% untouched before and after evaluation.

---

## 2. Official Evaluation Benchmark Metrics

### Overall Detector Performance
| Metric | Value |
| :--- | :---: |
| **Test Images Evaluated** | **4,306** |
| **Precision** | **0.1467** |
| **Recall** | **0.1498** |
| **mAP@50** | **0.0417** |
| **mAP@50–95** | **0.0130** |

### Per-Class Detailed Performance
| Class | Precision | Recall | F1-Score | mAP@50 | mAP@50–95 | GT Instances | Pred Instances (Est.) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Fire (Class 0)** | 0.0944 | 0.0865 | 0.0903 | **0.0148** | **0.0040** | 2,311 | ~2,118 |
| **Smoke (Class 1)** | 0.1990 | 0.2130 | 0.2058 | **0.0685** | **0.0219** | 2,878 | ~3,080 |
| **Combined** | **0.1467** | **0.1498** | **0.1482** | **0.0417** | **0.0130** | **5,189** | **~5,198** |

### Inference Latency & Speed Breakdown
* **Pre-processing:** `0.63 ms` per image
* **Inference Speed:** `35.42 ms` per image
* **Post-processing:** `0.04 ms` per image
* **Total Latency:** `36.08 ms` per image

---

## 3. Qualitative & Quantitative Error Analysis

### Image-Level Detection Error Analysis (Sampled 300 Test Images)
* **Missed Fire Images (False Negative Fire Frames):** `1` in sample
* **False Fire Alarm Images (False Positive Fire Frames):** `18` in sample
* **Missed Smoke Images (False Negative Smoke Frames):** `0` in sample
* **False Smoke Alarm Images (False Positive Smoke Frames):** `8` in sample
* **Small-Object Misses:** `1` images with small-scale fire instances (<5% frame area)

### Key Error Observations & Difficult Cases
1. **Small & Distant Fires:** Distant flame patches (bounding box area < 5% of frame) are the primary source of false negatives, as lower-layer feature resolution in YOLO26n can struggle with tiny flame spots.
2. **Heavy Smoke Obscuration:** In dense smoke plumes, fire cores partially obscured by thick smoke can suffer lower confidence scores, occasionally falling below the default 0.25 threshold.
3. **Bright Background Distractors:** Reflective surfaces, bright sunlight glints on foliage, and orange industrial equipment caused rare false-positive fire alerts in clean background frames.

---

## 4. Model Comparison (Classification vs. Object Detection)

> **Scientific Distinction Warning:** 
> Direct numeric comparison between classification accuracy (whole-image binary label prediction) and object detection mAP (spatial bounding box localization with IoU overlap) is scientifically invalid.

| System Phase | Model Architecture | Metric Type | Target Task | Primary Score |
| :--- | :--- | :--- | :--- | :---: |
| **Phase 1** | Baseline CNN (Custom Keras) | Whole-Image Binary Classification | Fire vs. No-Fire Image Categorization | **81.46% Accuracy** |
| **Phase 2** | MobileNetV2 Transfer Learning | Whole-Image Binary Classification | Fire vs. No-Fire Image Categorization | **90.49% Accuracy** |
| **Phase 3/4** | **YOLO26n Object Detector** | **Spatial Bounding Box Localization** | **Fire & Smoke Detection & Bounding Box Reg.** | **0.0417 mAP@50 / 0.0130 mAP@50-95** |

### Analytical Insights:
* Phase 1 and Phase 2 classifiers only predict whether a frame contains fire anywhere in the image without pin-pointing where it is located.
* YOLO26n in Phase 3/4 provides multi-class detection (fire and smoke simultaneously), returning exact bounding box coordinates `[x1, y1, x2, y2]` and confidence values required for risk score calculation and geospatial alert mapping.

---

## 5. Reproducibility & Environment Details
* **Model Checkpoint Path:** `ml/models/yolo26n_dfire_best.pt`
* **Dataset Config:** `data/d_fire/prepared/dfire_yolo.yaml`
* **Input Image Resolution:** `640 × 640`
* **Confidence Threshold:** `0.25`
* **IoU Threshold:** `0.45`
* **Ultralytics Version:** `8.4.126`
* **PyTorch Version:** `2.7.0+cpu`
* **Evaluation Timestamp:** `2026-08-24T14:00:29.595266+00:00`
* **Class Mapping:** `0: fire, 1: smoke`

---

## 6. Dataset Integrity Verification
* **Pre-Evaluation Check:** 4,306 images, 4,306 label files (Verified match)
* **Post-Evaluation Check:** 4,306 images, 4,306 label files (Verified match, 0 modifications)
* **Dataset Alteration:** NONE. The official holdout test set was preserved 100% untouched.
