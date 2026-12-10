# FIREGUARD AI — Phase 3.2 Dataset Preparation & Validation Report

## Preparation Status: **`READY FOR DETECTOR TRAINING`**

- **Source Dataset**: `C:\projects\fireguard\data\d_fire\D-Fire`
- **Prepared Dataset**: `C:\projects\fireguard\data\d_fire\prepared`
- **YOLO Config File**: `C:\projects\fireguard\data\d_fire\prepared\dfire_yolo.yaml`
- **Validation Split Seed**: `42` (Val ratio: 20%)

---

## Dataset Splits Summary

| Split | Images | Labels | Valid Bounding Boxes | Fire Images | Smoke Images | Both | Negative Images |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Train** | 13777 | 13777 | 17105 | 6759 | 3751 | 2999 | 6266 |
| **Val** | 3444 | 3444 | 4245 | 1685 | 956 | 764 | 1567 |
| **Test** *(Untouched)* | 4306 | 4306 | 5189 | 2081 | 1115 | 895 | 2005 |
| **Total** | **21527** | **21527** | **26539** | — | — | — | — |

---

## Exact Annotation Accounting Reconciliation

* **Original D-Fire Parsed Rows**: `26557`
* **Originally Valid Annotations**: `26531`
* **Repaired Annotations (Float Overflow Clipped)**: `8`
* **Dropped Annotations (Zero Area)**: `18`
* **Final Prepared Annotations**: `26539`

$$	ext{Original Rows (26557)} = 	ext{Valid (26531)} + 	ext{Repaired (8)} + 	ext{Dropped (18)}$$

$$	ext{Final Prepared (26539)} = 	ext{Valid (26531)} + 	ext{Repaired (8)}$$

---

## Audit & Test-Set Reconciliation

* **Audit vs Prepared Total**: Audit reported 26,531 valid boxes. 8 float overflow boxes were repaired (clipped to [0,1]). $26,531 + 8 = 26,539$ final prepared boxes.
* **Audit vs Prepared Test**: Audit reported 5,181 test valid boxes. 8 float overflow boxes were repaired. $5,181 + 8 = 5,189$ final test boxes. Test image count remains 4,306 (100% identical).

---

## Cross-Split Data Leakage Verification

- **Train ↔ Val Hash Collisions**: `0`
- **Train ↔ Test Hash Collisions**: `0`
- **Val ↔ Test Hash Collisions**: `0`
- **Data Leakage Status**: **`ZERO LEAKAGE (PASSED)`**
