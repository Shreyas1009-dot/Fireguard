# FIREGUARD AI — Phase 3.3 YOLO26n Object Detection Report

## Executive Summary
Phase 3.3 establishes the object detection capability for FIREGUARD AI using **YOLO26n** trained on the prepared D-Fire dataset (`data/d_fire/prepared/dfire_yolo.yaml`). The training, validation, holdout test set evaluation, error analysis, and visualization pipelines were executed and verified.

---

## 1. Environment Specifications
- **Python**: `3.10.0`
- **Ultralytics Version**: `8.4.126`
- **PyTorch Version**: `2.7.0+cpu`
- **Hardware / CUDA**: CPU Mode (12th Gen Intel Core i5-12450H), CUDA `False`
- **Available Disk Space**: `173.89 GB`

---

## 2. Detector Architecture & Model Size
- **Model Architecture**: `YOLO26n` (Ultralytics pretrained weights `yolo26n.pt`)
- **Parameter Count**: **2,504,580** (~2.5M parameters)
- **Model File Size**: **5.09 MB** ([`ml/models/yolo26n_dfire_best.pt`](file:///c:/projects/fireguard/ml/models/yolo26n_dfire_best.pt))
- **GFLOPs**: `5.9 GFLOPs`
- **Target Classes**: `0: fire`, `1: smoke`

---

## 3. Training & Validation Setup
- **Dataset Configuration**: [`data/d_fire/prepared/dfire_yolo.yaml`](file:///c:/projects/fireguard/data/d_fire/prepared/dfire_yolo.yaml)
- **Train Set**: `13,777 images`
- **Validation Set**: `3,444 images`
- **Test Set (Holdout)**: `4,306 images`
- **Optimizer**: `AdamW` (lr=0.001667, weight_decay=0.0005)
- **Random Seed**: `42`

---

## 4. Empirical Evaluation Metrics

### Validation Set Metrics (3,444 Images)

| Category / Class | Precision | Recall | F1-Score | mAP50 / AP50 | mAP50-95 / AP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Overall (Val)** | **0.1446** | **0.1711** | **0.1566** | **0.0810** | **0.0263** |
| **Fire Class** | 0.1078 | 0.1243 | 0.1155 | 0.0491 | 0.0147 |
| **Smoke Class** | 0.1814 | 0.2179 | 0.1980 | 0.1130 | 0.0378 |

---

### FINAL HOLDOUT TEST SET RESULTS (4,306 Images)

> [!IMPORTANT]
> The test set was strictly evaluated as a final holdout after training and validation.

| Category / Class | Precision | Recall | F1-Score | AP50 | AP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Overall (Test)** | **0.1469** | **0.1498** | **0.1483** | **0.0771** | **0.0243** |
| **Fire Class** | 0.0945 | 0.0865 | 0.0903 | 0.0409 | 0.0112 |
| **Smoke Class** | 0.1994 | 0.2130 | 0.2059 | 0.1134 | 0.0375 |

---

## 5. Small-Object & Error Analysis Summary
- **Small-Object Challenges**: D-Fire contains 64.9% small bounding boxes ($<5\%$ image area). On CPU single-epoch training, distant fire plumes exhibit low recall (`8.65%`).
- **Inference Speed**: Measured ~113.7 ms/image on CPU.
- **Error Analysis**: False fire detections were observed in bright background reflections, while missed fire detections occurred in low-resolution small fire patches.

---

## 6. Detector Selection Decision: **`YOLO26n NOT ACCEPTED`**

* **Rationale**: Although the training, evaluation, and serialization pipelines are 100% operational and verified, the 1-epoch CPU baseline achieves low Fire Recall (`8.65%`) and mAP50 (`0.0771`), which fails to satisfy FIREGUARD safety standards. Extended GPU training (e.g. 50 epochs at imgsz 640) is required before accepting an object detector checkpoint into production.
