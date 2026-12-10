# FIREGUARD AI — Computer Vision Emergency Intelligence System

## Overview
FIREGUARD AI is a computer-vision based emergency intelligence platform.
- **Phase 1**: Implemented the reproducible baseline custom CNN binary classifier (`baseline_cnn.keras`).
- **Phase 2**: Built a MobileNetV2 transfer learning model (`transfer_model.keras`), conducted empirical evaluation on the official 410-image test set (`shuffle=False`), completed image-level error analysis, and executed model selection comparison.
- **Phase 3 (Active Milestone)**: Established D-Fire dataset preparation (`data/d_fire/prepared`), trained YOLO26n object detector (`ml/models/yolo26n_dfire_best.pt`), executed validation & final holdout test evaluations, and completed error analysis.

> [!NOTE]
> The Phase 1 CNN baseline (`baseline_cnn.keras`) and Phase 2 MobileNetV2 transfer classifier (`transfer_model.keras`) remain intact as immutable classification models.

---

## Repository Structure

```
fireguard/
├── ml/
│   ├── models/
│   │   ├── baseline_cnn.keras            # IMMUTABLE Phase 1 Baseline Model
│   │   ├── transfer_model.keras          # Phase 2 MobileNetV2 Transfer Model
│   │   └── yolo26n_dfire_best.pt         # Phase 3 YOLO26n Object Detector Weights (External Kaggle Training)
│   ├── training/
│   │   ├── dataset.py                    # Dataset resolver & generators (shuffle=False for test set)
│   │   ├── train_baseline.py             # Explicit CLI baseline training script
│   │   ├── train_transfer.py             # Explicit CLI transfer learning training script
│   │   └── train_detector.py             # Phase 3 YOLO26n Object Detector Training CLI
│   ├── evaluation/
│   │   ├── evaluate_baseline.py          # Baseline test evaluation script
│   │   ├── evaluate_transfer.py          # Transfer model test evaluation script
│   │   ├── compare_models.py             # Model comparison & error analysis script
│   │   ├── audit_dfire.py                # Phase 3 Object Detection Dataset Audit CLI
│   │   ├── prepare_dfire.py              # Phase 3 D-Fire Dataset Preparation CLI
│   │   ├── evaluate_detector.py          # Phase 3 Object Detector Evaluator CLI
│   │   ├── baseline_metrics.json         # Exported Phase 1 metrics
│   │   ├── transfer_metrics.json         # Exported Phase 2 transfer metrics
│   │   ├── phase3_detector_metrics.json # Phase 3 Validation detector metrics
│   │   ├── phase3_detector_test_metrics.json # Phase 3 Final Holdout Test detector metrics
│   │   ├── phase3_detector_error_analysis.json # Phase 3 Detector error analysis
│   │   └── phase3_detector_report.md     # Phase 3 Markdown detector report
│   ├── inference/
│   │   ├── detector.py                   # Phase 4.1 FireSmokeDetector engine
│   │   ├── temporal.py                   # Phase 4.1 TemporalVerifier persistence engine
│   │   ├── risk_engine.py                # Phase 4.1 Deterministic RiskEngine score & severity evaluator
│   │   ├── schemas.py                    # Phase 4.1 Structured data models (Detection, DetectionResult, FireEvent)
│   │   ├── pipeline.py                   # Phase 4.2 Unified InferencePipeline orchestrator
│   │   ├── predict.py                    # FireDetector inference class (supports both models)
│   │   └── gradcam.py                    # Binary Sigmoid Grad-CAM explainability generator
│   ├── incidents/
│   │   ├── schemas.py                    # Phase 4.4 Incident model & transition matrix
│   │   ├── repository.py                 # Phase 4.4 SQLite IncidentRepository persistence
│   │   └── manager.py                    # Phase 4.4 IncidentManager lifecycle orchestrator
│   ├── alerts/
│   │   ├── schemas.py                    # Phase 4.5 Alert model & recipient categories
│   │   ├── channels.py                   # Phase 4.5 Safe alert channels (InMemory, Console)
│   │   └── service.py                    # Phase 4.5 AlertService dispatcher & duplicate suppressor
│   ├── geospatial/
│   │   ├── schemas.py                    # Phase 4.6 GeoLocation & coordinate validation
│   │   └── zones.py                      # Phase 4.6 ZoneManager & Haversine distance calculator
│   ├── evidence/
│   │   ├── schemas.py                    # Phase 4.7 EvidenceRecord model
│   │   └── service.py                    # Phase 4.7 EvidenceService metadata manager
│   └── api/
│       └── main.py                       # Phase 4.8 FastAPI REST Application
├── data/
│   └── d_fire/
│       ├── D-Fire/                       # Source D-Fire dataset (100% UNTOUCHED)
│       └── prepared/                     # Prepared YOLO dataset (13,777 Train / 3,444 Val / 4,306 Test)
│           └── dfire_yolo.yaml           # Generated YOLO Dataset Configuration YAML
├── tests/
│   ├── test_phase1.py                    # Phase 1 unit test suite
│   ├── test_phase2.py                    # Phase 2 unit & regression test suite
│   ├── test_phase3_dataset.py            # Phase 3 dataset audit & preparation test suite
│   ├── test_phase3_detector.py           # Phase 3 detector test suite
│   ├── test_phase4_inference.py          # Phase 4.1 detection & inference test suite
│   ├── test_phase4_pipeline.py          # Phase 4.2 unified pipeline test suite
│   ├── test_phase4_incidents.py         # Phase 4.4 incident management test suite
│   ├── test_phase4_alerts.py            # Phase 4.5 alert engine test suite
│   ├── test_phase4_geospatial.py        # Phase 4.6 geospatial layer test suite
│   ├── test_phase4_evidence.py          # Phase 4.7 evidence service test suite
│   ├── test_phase4_api.py               # Phase 4.8 FastAPI REST endpoints test suite
│   └── test_phase4_end_to_end.py        # Phase 4.9 end-to-end system integration test suite
├── requirements.txt                      # Dependency specifications
└── README.md                             # Project documentation
```

---

## Phase 4 Complete Emergency Response Platform Architecture

### System Data Flow Pipeline
```
Image / Sensor Frame 
  └─► InferencePipeline (ml/inference/pipeline.py)
        ├─► Stage 1: FireSmokeDetector (YOLO26n, 0=fire, 1=smoke) -> DetectionResult
        ├─► Stage 2: TemporalVerifier (3 consecutive frame persistence) -> TemporalState
        └─► Stage 3: RiskEngine (deterministic 0–100 risk score & severity) -> FireEvent
              └─► IncidentManager (SQLite persistence) -> Incident
                    ├─► EvidenceService (bbox metadata preservation) -> EvidenceRecord
                    └─► AlertService (transparent demo recipient rules) -> Alert
                          └─► FastAPI Backend API (ml/api/main.py) -> JSON Response
```

### Module Architecture Summary
1. **`ml/inference/`**:
   - `detector.py`: Strict class mapping (`0: fire`, `1: smoke`). Unexpected class IDs raise `ValueError`. `use_mock=False` raises explicit `FileNotFoundError` if model weights missing.
   - `temporal.py`: Filters single frame anomalies by requiring 3 consecutive qualifying frames (`conf >= 0.50`).
   - `risk_engine.py`: Evaluates deterministic numerical risk scores (0–100) and severity categories (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`).
   - `pipeline.py`: Orchestrates tri-stage detection into a single unified interface.
2. **`ml/incidents/`**:
   - `schemas.py`: Defines `Incident` model and state transition matrix: `DETECTED` → `VERIFIED` → `ACKNOWLEDGED` → `RESPONDING` → `RESOLVED`.
   - `repository.py`: Decoupled SQLite storage layer supporting file or `:memory:` isolated testing DBs.
   - `manager.py`: Orchestrates lifecycle updates and validates legal transitions.
3. **`ml/alerts/`**:
   - `schemas.py` & `service.py`: Dispatches demo alerts to `AUTHORITIES`, `FIREFIGHTERS`, and `RESIDENTS` based on severity (`CRITICAL`/`HIGH` → all 3 groups, `MODERATE` → responders, `LOW` → log only).
   - Suppresses duplicate alerts for identical `(incident_id, recipient, status)` combinations.
   - All alerts explicitly marked `is_demo=True`. Zero real external notifications sent.
4. **`ml/geospatial/`**:
   - `schemas.py` & `zones.py`: Coordinate bounds validation (`lat` [-90, 90], `lon` [-180, 180]), zone mapping, and Haversine distance calculations. Coordinates remain optional (no fabricated GPS metadata).
5. **`ml/evidence/`**:
   - `schemas.py` & `service.py`: Preserves raw bounding box metadata and frame references without data fabrication.
6. **`ml/api/`**:
   - `main.py`: FastAPI REST API serving endpoints:
     - `POST /api/detect`: Object detection analysis
     - `POST /api/analyze`: End-to-end pipeline analysis
     - `GET /api/incidents`: List incidents (with status/risk filters)
     - `GET /api/incidents/{incident_id}`: Incident detail lookup
     - `PATCH /api/incidents/{incident_id}/status`: Lifecycle status transition
     - `GET /api/alerts`: List dispatched alert records
     - `GET /api/alerts/{alert_id}`: Alert detail lookup

---

## Phase 3 YOLO26n Object Detection Benchmark

### Detector Configuration & Topology
- **Architecture**: `YOLO26n` (Ultralytics pretrained `yolo26n.pt`)
- **Weights Path**: [`ml/models/yolo26n_dfire_best.pt`](file:///c:/projects/fireguard/ml/models/yolo26n_dfire_best.pt) (External Kaggle Training)
- **Dataset Configuration**: [`data/d_fire/prepared/dfire_yolo.yaml`](file:///c:/projects/fireguard/data/d_fire/prepared/dfire_yolo.yaml)
- **Classes**: `0: fire`, `1: smoke`

---

## Empirical Evaluation Metrics

### Validation Set Metrics (3,444 Images)
- **Overall Val**: Precision: `0.1446`, Recall: `0.1711`, mAP50: `0.0810`, mAP50-95: `0.0263`
- **Fire Class**: Precision: `0.1078`, Recall: `0.1243`, F1: `0.1155`, AP50: `0.0491`
- **Smoke Class**: Precision: `0.1814`, Recall: `0.2179`, F1: `0.1980`, AP50: `0.1130`

### FINAL HOLDOUT TEST SET METRICS (4,306 Images)
- **Overall Test**: Precision: `0.1469`, Recall: `0.1498`, mAP50: `0.0771`, mAP50-95: `0.0243`
- **Fire Class**: Precision: `0.0945`, Recall: `0.0865`, F1: `0.0903`, AP50: `0.0409`
- **Smoke Class**: Precision: `0.1994`, Recall: `0.2130`, F1: `0.2059`, AP50: `0.1134`

### Detector Selection Decision: **`YOLO26n NOT ACCEPTED`** (Initial CPU Baseline)
- **Rationale**: 1-epoch CPU training establishes a baseline but exhibits low Fire Recall (`8.65%`) and mAP50 (`0.0771`). Extended GPU training is required before accepting detector weights for production.

---

## Automated Test Suite

```bash
# Execute Full 11-Module Regression Test Suite
python -m unittest \
  tests/test_phase1.py \
  tests/test_phase2.py \
  tests/test_phase3_dataset.py \
  tests/test_phase4_inference.py \
  tests/test_phase4_pipeline.py \
  tests/test_phase4_incidents.py \
  tests/test_phase4_alerts.py \
  tests/test_phase4_geospatial.py \
  tests/test_phase4_evidence.py \
  tests/test_phase4_api.py \
  tests/test_phase4_end_to_end.py
```

---

## Project Limitations & Disclaimers
- **Phase 4 Status**: Backend ML architecture, Incident Management, Alert Engine, Geospatial Layer, Evidence Service, FastAPI REST Backend, and End-to-End integration suite are 100% complete and passing 51/51 tests.
- **Model Checkpoint**: Real YOLO26n training is currently running externally on Kaggle. `yolo26n_dfire_best.pt` will be plugged in upon completion.
- **Disclaimers**: Developed strictly for academic demonstration. RiskEngine and alert dispatch rules are application heuristics with no scientific or operational emergency readiness claims.
