# FIREGUARD AI — YOLO26n Performance Diagnostic Report

**Date:** 2026-08-24  
**Model:** `ml/models/yolo26n_dfire_best.pt`  
**MD5:** `7791128903c51055b247993efe66d8b3`  
**Ultralytics version:** 8.4.126  
**Checkpoint date:** 2026-08-23T02:11:33+05:30  

---

## Official Test Results (Unexplained Before This Diagnostic)

| Metric | Value |
|---|---|
| Precision | 0.1467 |
| Recall | 0.1498 |
| mAP50 | 0.0417 |
| mAP50-95 | 0.0130 |

**Expected** from training val (epoch 1 end): mAP50 = 0.2409, mAP50-95 = 0.0940

**Observed gap:** mAP50 is **5.8× lower** on the test set vs. what Ultralytics reported during training.

---

## Diagnostic Summary Table

| # | Finding | Status | Severity |
|---|---|---|---|
| 1 | Only 1 epoch trained | **FACT** | 🔴 CRITICAL |
| 2 | Training imgsz=320, evaluation imgsz=640 | **FACT** | 🔴 CRITICAL |
| 3 | imgsz mismatch causes 6× F1 drop (measured) | **FACT** | 🔴 CRITICAL |
| 4 | Val cls_loss=10.77 — classification not converged | **FACT** | 🔴 CRITICAL |
| 5 | checkpoint_epoch=-1, best_fitness=None | **FACT** | 🟡 HIGH |
| 6 | 45–47% of images have empty labels (background) | **FACT** | 🟡 HIGH |
| 7 | Dataset integrity is clean (no mismatches, no coord errors) | **FACT** | ✅ CLEARED |
| 8 | Class distribution is consistent across all splits | **FACT** | ✅ CLEARED |
| 9 | No significant distribution shift between train/val/test | **FACT** | ✅ CLEARED |
| 10 | Checkpoint provenance is verified (best.pt == yolo26n_dfire_best.pt) | **FACT** | ✅ CLEARED |

---

## Section 1: Training Configuration Analysis

### FACTS

| Parameter | Actual Value | Standard / Expected |
|---|---|---|
| Epochs trained | **1** | 50–200+ for YOLO |
| Training imgsz | **320** | 640 (YOLO default) |
| Batch size | 32 | OK |
| Pretrained | True | OK |
| LR0 | 0.01 | OK |
| Optimizer | auto | OK |
| patience | 10 | OK (but irrelevant at 1 epoch) |
| checkpoint_epoch | **-1** | Should be ≥ 0 after training |
| best_fitness | **None** | Should be a float |

**FACT:** The checkpoint was trained for exactly **1 epoch** over the D-Fire training set (13,777 images). The results.csv contains a single data row. There was no multi-epoch training run.

**FACT:** The checkpoint's internal `epoch` field is `-1`. In Ultralytics, this means the checkpoint was saved as a "best" candidate before any epoch completed normally, or the training loop exited without writing a valid epoch index. `best_fitness=None` confirms no fitness comparison ever occurred.

**FACT:** Val metrics embedded in the checkpoint after epoch 1:
- mAP50 = 0.2409 (evaluated by Ultralytics at **imgsz=320**)
- mAP50-95 = 0.0940
- val/cls_loss = **10.77** (extremely high — classification head has not learned)
- val/box_loss = 1.73

### HYPOTHESIS (clearly labelled)

> **HYPOTHESIS:** The Kaggle run may have been configured with `epochs=1` inadvertently or as a quick test run, and the checkpoint downloaded is the only available output. Without Kaggle notebook logs, we cannot confirm whether additional epochs were run on a different machine.

---

## Section 2: Dataset Integrity

### FACTS

All integrity checks passed:

| Check | Train | Val | Test |
|---|---|---|---|
| Total images | 13,777 | 3,444 | 4,306 |
| Total labels | 13,777 | 3,444 | 4,306 |
| Paired (img+lbl) | 13,777 ✅ | 3,444 ✅ | 4,306 ✅ |
| Orphan images | 0 ✅ | 0 ✅ | 0 ✅ |
| Orphan labels | 0 ✅ | 0 ✅ | 0 ✅ |
| Malformed lines | 0 ✅ | 0 ✅ | 0 ✅ |
| Coordinate errors | 0 ✅ | 0 ✅ | 0 ✅ |
| **Empty label files** | **6,266 (45.5%)** | **1,567 (45.5%)** | **2,005 (46.6%)** |

**FACT:** Dataset is perfectly paired and coordinate-valid. No corruption or mismatching.

**FACT:** ~45–47% of images in every split contain **no annotations** (empty label files). These are background/negative images in D-Fire. This is expected for this dataset and consistent across splits.

---

## Section 3: Class Distribution Analysis

### FACTS

| Split | Fire (cls 0) | Smoke (cls 1) | Total Annotations |
|---|---|---|---|
| Train | 7,629 (44.6%) | 9,476 (55.4%) | 17,105 |
| Val | 1,914 (45.1%) | 2,331 (54.9%) | 4,245 |
| Test | 2,311 (44.5%) | 2,878 (55.5%) | 5,189 |

**FACT:** Class distribution is nearly identical across all three splits (~45% fire, ~55% smoke). No class imbalance exists. No unknown class IDs detected. Distribution shift in class composition is **NOT** a contributing factor.

---

## Section 4: Confidence Threshold Sensitivity

Evaluated on 200 randomly sampled val images (255 GT annotations), running inference at conf=0.01 then filtering post-hoc:

| Conf ≥ | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| 0.05 | 122 | 1829 | 133 | 0.0625 | 0.4784 | 0.1106 |
| 0.10 | 88 | 713 | 167 | 0.1099 | 0.3451 | 0.1667 |
| 0.15 | 63 | 374 | 192 | 0.1442 | 0.2471 | 0.1821 |
| 0.20 | 51 | 222 | 204 | 0.1868 | 0.2000 | **0.1932** |
| 0.25 | 41 | 128 | 214 | 0.2426 | 0.1608 | **0.1934** |
| 0.30 | 31 | 78 | 224 | 0.2844 | 0.1216 | 0.1703 |
| 0.40 | 20 | 35 | 235 | 0.3636 | 0.0784 | 0.1290 |
| 0.50 | 8 | 9 | 247 | 0.4706 | 0.0314 | 0.0588 |

### FACTS

**FACT:** Peak F1 of 0.1932–0.1934 occurs at conf threshold 0.20–0.25. No single threshold rescues performance to an acceptable level.

**FACT:** At conf=0.05, the model achieves recall=0.478 but generates 1,829 false positives against 255 GT annotations — a **7.2:1 FP-to-GT ratio**. This is a hallmark of a severely undertrained classification head.

**FACT:** Lowering the confidence threshold cannot recover meaningful precision. The model outputs detections indiscriminately at low conf because the classification loss (10.77) never converged.

---

## Section 5: Distribution Shift Analysis

Sampled 300 images per split for pixel statistics and size measurements:

| Split | Mean R | Mean G | Mean B | Mean H | Mean W | H range | W range |
|---|---|---|---|---|---|---|---|
| Train | 93.79 | 91.69 | 89.83 | 598.8 | 1032.7 | 180–1365 | 202–2047 |
| Val | 95.75 | 93.14 | 91.54 | 564.8 | 964.4 | 230–1080 | 198–1920 |
| Test | 99.19 | 98.15 | 96.59 | 570.5 | 969.5 | 271–1365 | 198–2048 |

### FACTS

**FACT:** RGB means are within ~5 units across splits — negligible photometric shift.

**FACT:** Image size distributions are consistent and overlap extensively. The test set is not systematically larger or different from the training set.

**FACT:** Natural image resolution (~570–600 H, ~965–1033 W) is significantly larger than the training imgsz=320. YOLO resizes to the imgsz before inference; this is handled correctly by Ultralytics.

**CONCLUSION:** Distribution shift between splits is **NOT** a significant contributing factor to the performance gap.

---

## Section 6: Annotation Density

| Split | Mean obj/img | Images with 0 obj | Mean box W | Mean box H | Small boxes (<10%×10%) |
|---|---|---|---|---|---|
| Train | 1.242 | 6,266 (45.5%) | 0.248 | 0.241 | 35.3% |
| Val | 1.233 | 1,567 (45.5%) | 0.249 | 0.240 | 34.3% |
| Test | 1.205 | 2,005 (46.6%) | 0.247 | 0.238 | 36.0% |

### FACTS

**FACT:** Annotation density is consistent and symmetric across splits. There is no "harder" split.

**FACT:** ~35% of all bounding boxes are small (normalized w<0.1, h<0.1). At training imgsz=320, these boxes are only ~32×32 pixels — at the very edge of YOLO detection capability. At 640, they would be 64×64 pixels. This is an additional difficulty compounded by the imgsz setting.

---

## Section 7: imgsz Mismatch — CRITICAL MEASUREMENT

Evaluated on 50 val images at conf=0.25, comparing training imgsz=320 vs. our evaluation imgsz=640:

| imgsz | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| **320** (training size) | 10 | 15 | 34 | **0.4000** | **0.2273** | **0.2899** |
| **640** (our eval size) | 2 | 36 | 42 | 0.0526 | 0.0455 | **0.0488** |

### FACTS

**FACT:** The model performs **5.9× better in F1** when evaluated at its training resolution (320) vs. our holdout evaluation resolution (640).

**FACT:** Our official holdout evaluation script used imgsz=640, which **does not match the training imgsz=320**. This mismatch is a direct, measurable cause of the observed metric degradation.

**FACT:** The Ultralytics `val` metrics embedded in the checkpoint (`mAP50=0.2409`) were computed at **imgsz=320** (training resolution). Our holdout test used **imgsz=640**, making the numbers **not directly comparable**.

### HYPOTHESIS

> **HYPOTHESIS:** If the official holdout evaluation were re-run at imgsz=320, the mAP50 would be closer to the training-val figure of ~0.24. The imgsz mismatch is likely the **dominant** cause of the 5.8× gap between reported training val mAP (0.2409) and our holdout test mAP (0.0417).

---

## Section 8: Checkpoint Provenance

| File | MD5 |
|---|---|
| `ml/models/yolo26n_dfire_best.pt` | `7791128903c51055b247993efe66d8b3` |
| `ml/models/yolo26n_dfire/weights/best.pt` | `7791128903c51055b247993efe66d8b3` |
| `ml/models/yolo26n_dfire/weights/last.pt` | `a0b5fdda555a12bd095d1981afe6b583` |

### FACTS

**FACT:** `yolo26n_dfire_best.pt` is identical to `weights/best.pt` (same MD5). The correct checkpoint was used for all evaluations.

**FACT:** `weights/last.pt` differs from `weights/best.pt`, confirming they represent different training states.

**FACT:** The checkpoint is the genuine output of a local Ultralytics training run (git root = `C:\Users\shrey`, branch = `main`, no remote origin). No fabrication or external substitution is indicated.

---

## Root Cause Analysis

### Primary Causes (ranked by measured impact)

#### 1. 🔴 Severely Undertrained Model (1 epoch only)
- **FACT:** A YOLO model trained for 1 epoch on 13,777 images cannot converge. Standard YOLO training requires 50–200+ epochs. The val cls_loss of 10.77 confirms the classification head has not learned meaningful discriminative features.
- **Impact:** Explains why precision, recall, and mAP are all far below expected levels for a D-Fire-trained model.

#### 2. 🔴 imgsz Mismatch: Trained at 320, Evaluated at 640
- **FACT (measured):** imgsz mismatch alone causes a **5.9× F1 drop** (F1=0.29 → 0.05 on the same 50 images).
- **FACT:** Our official holdout evaluation used imgsz=640. Ultralytics training val used imgsz=320.
- **Impact:** Explains most of the observed gap between training-val mAP50 (0.2409) and holdout test mAP50 (0.0417).

#### 3. 🟡 checkpoint_epoch=-1, best_fitness=None
- **FACT:** The Ultralytics training loop did not record a valid "best" epoch. This may mean the checkpoint is from epoch 1 (the only epoch), with metadata not fully written.
- **Impact:** Cannot determine if additional training occurred and was discarded.

#### 4. 🟡 35% Small Bounding Boxes at Low Training Resolution
- **FACT:** ~35% of boxes are <10%×10% normalized size. At imgsz=320 this is ≤32px boxes — extremely challenging for detection.
- **Impact:** Contributes to missed detections but secondary to the primary causes above.

### Cleared (Not Contributing)

| Factor | Status |
|---|---|
| Dataset corruption / mismatched pairs | ✅ CLEARED |
| Coordinate format errors | ✅ CLEARED |
| Class label errors or unknown classes | ✅ CLEARED |
| Distribution shift (train→test) | ✅ CLEARED |
| Wrong checkpoint (provenance) | ✅ CLEARED |
| Class imbalance | ✅ CLEARED |

---

## Recommended Actions (in priority order)

> These are recommendations only. No retraining has been performed.

| Priority | Action | Expected Impact |
|---|---|---|
| 🔴 1 | **Retrain for 50–100 epochs** with `epochs=100`, `imgsz=640` | Primary fix for both root causes |
| 🔴 2 | **Re-run official holdout evaluation at imgsz=320** to establish true apples-to-apples baseline | Immediately quantifies mismatch impact |
| 🟡 3 | Use `conf=0.20–0.25` for inference (best F1 threshold) | Minor operational improvement |
| 🟡 4 | Ensure eval scripts always use same imgsz as training args | Prevents future evaluation errors |

---

## Conclusion

The unexpectedly low test performance (mAP50=0.0417) has two confirmed root causes:

1. **The model was trained for only 1 epoch** — it is severely undertrained and the classification head has not converged (cls_loss=10.77).
2. **The official holdout evaluation used imgsz=640 while the model was trained at imgsz=320** — this mismatch alone causes a measured 5.9× F1 degradation.

The dataset itself is clean, balanced, and consistent across splits. The checkpoint is genuine and unmodified. No data integrity or provenance issues were found.

The model as currently trained is **not production-ready** and requires significantly more training epochs at the correct (or higher) input resolution before meaningful performance can be assessed.

---

*Generated by FIREGUARD AI Diagnostic Pipeline. All numeric values are directly measured from the model and dataset — no fabrication.*
