# FIREGUARD AI — Phase 3 Dataset Audit Report

## Audit Overview
- **Dataset Path**: `C:\projects\fireguard\data\d_fire\D-Fire`
- **Dataset Discovered**: `True`
- **Quality Decision**: **`SUITABLE`**
- **Rationale**: Dataset structure valid with 21527 images and 26531 valid annotations across splits.

---

## Dataset Summary Statistics

| Category | Count |
| :--- | :---: |
| **Total Images** | 21527 |
| **Total Label Files** | 21527 |
| **Total Valid Bounding Boxes** | 26531 |
| **Fire Images** | 10517 |
| **Smoke Images** | 5822 |
| **Images with Both Fire & Smoke** | 4653 |
| **Negative Images** | 9841 |

---

## Class Distribution
- **fire**: 11846 bounding boxes
- **smoke**: 14685 bounding boxes

---

## Annotation Validation Breakdown
- **Valid Bounding Boxes**: 26531
- **Malformed Lines**: 0
- **Out of Bounds Coordinates**: 0
- **Invalid Box Dimensions**: 26
- **Missing Annotation Files**: 0

---

## Split Distribution

| Split | Images | Labels | Valid Boxes | Fire Imgs | Smoke Imgs | Both | Negative |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **train** | 17221 | 17221 | 21350 | 8444 | 4707 | 3763 | 7833 |
| **val** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **test** | 4306 | 4306 | 5181 | 2073 | 1115 | 890 | 2008 |

---

## Cross-Split Leakage & Duplicate Analysis
- **Duplicate Images Detected Across Splits**: 0
