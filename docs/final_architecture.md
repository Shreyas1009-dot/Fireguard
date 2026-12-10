# FIREGUARD AI — Final Architecture Specification

## System Dataflow Architecture

```
                               ┌──────────────────────────────────────────────┐
                               │           FIREGUARD AI PLATFORM              │
                               └──────────────────────┬───────────────────────┘
                                                      │
         ┌────────────────────────────────────────────┼────────────────────────────────────────────┐
         │                                            │                                            │
         ▼                                            ▼                                            ▼
 ┌──────────────┐                             ┌──────────────┐                             ┌──────────────┐
 │  REAL DATA   │                             │  DEMO MODE   │                             │ REAL MODELS  │
 └──────┬───────┘                             └──────┬───────┘                             └──────┬───────┘
        │                                            │                                            │
        ▼                                            ▼                                            ▼
┌────────────────┐                          ┌────────────────┐                           ┌────────────────┐
│  NASA FIRMS    │                          │ D-Fire Samples │                           │ YOLO26n Engine │
│  Active-Fire   │                          │ Demo Playback  │                           │ yolo26n_dfire  │
│  NRT Stream    │                          │ Visual Inputs  │                           │ _best.pt       │
└───────┬────────┘                          └───────┬────────┘                           └───────┬────────┘
        │                                           │                                            │
        ▼                                           ▼                                            ▼
┌────────────────┐                          ┌────────────────┐                           ┌────────────────┐
│ Satellite Obs  │                          │  Real YOLO26n  │                           │ Temporal       │
│ Table (SQLite) │                          │  Frame Predict │                           │ Verifier (N=3) │
└───────┬────────┘                          └───────┬────────┘                           └───────┬────────┘
        │                                           │                                            │
        └─────────────────────┬─────────────────────┘                                            │
                              │                                                                  │
                              ▼                                                                  ▼
                    ┌──────────────────┐                                               ┌──────────────────┐
                    │ Incident Manager │ ◄──────────────────────────────────────────── │ RiskEngine       │
                    │ SQLite Storage   │                                               │ Score (0-100)    │
                    └─────────┬────────┘                                               └──────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │   AlertService   │
                    └─────────┬────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ Twilio WhatsApp  │
                    │ Provider         │
                    └─────────┬────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ TWILIO_WHATSAPP  │
                    │ _TO Contact      │
                    └──────────────────┘
```

---

## Component Layer Breakdown

### 1. External Real-World Layer (NASA FIRMS)
- **Data Source**: NASA FIRMS NRT active fire satellite observations.
- **Provider**: `FIRMSClient` (`ml/firms/client.py`).
- **Endpoint**: `https://firms.modaps.eosdis.nasa.gov/api/area/csv`.
- **Sensors**: VIIRS (NOAA-20, Suomi NPP), MODIS.
- **Freshness**: ISO 8601 UTC timestamps with automatic data age categorization (`FRESH`, `RECENT`, `STALE`, `EXPIRED`).
- **Storage**: `ObservationRepository` SQLite table with 7-day automatic cleanup and composite deduplication.

### 2. Neural Network Inference Pipeline
- **Canonical Model**: `ml/models/yolo26n_dfire_best.pt` (YOLO26n architecture, 50 epochs trained on D-Fire).
- **Detector**: `FireSmokeDetector` (`ml/inference/detector.py`).
- **Classes**: `0 = fire`, `1 = smoke`.
- **Temporal Verification**: `TemporalVerifier` requiring 3 consecutive detection frames to confirm event.
- **Risk Engine**: `RiskEngine` calculating 0–100 risk score and severity (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`).

### 3. Incident & Evidence Management
- **Incident Storage**: `IncidentRepository` (`ml/incidents/repository.py`) in `data/incidents.db`.
- **Incident Lifecycle**: Enforced state transitions (`DETECTED → VERIFIED → ACKNOWLEDGED → RESPONDING → RESOLVED`).
- **Evidence Storage**: `EvidenceRepository` (`ml/evidence/repository.py`) storing detection frames, bounding boxes, risk metrics, and model provenance.

### 4. Alert & WhatsApp Notification Engine
- **Provider**: `TwilioWhatsAppProvider` (`ml/alerts/channels.py`).
- **Flow**: `AlertService` → `TwilioWhatsAppProvider` → `TWILIO_WHATSAPP_FROM` → `TWILIO_WHATSAPP_TO`.
- **Scope**: **WHATSAPP ONLY** to configured test recipient.
- **Deduplication**: Suppresses duplicate alerts for the same incident and status.
- **Security**: Redacts credentials from all logs, API responses, and exception messages.

### 5. Frontend Operational Dashboard
- **Framework**: React 18 + Vite.
- **Modes**:
  - `REAL DATA`: Live GIS operational map displaying real NASA FIRMS satellite observations (`🛰` markers), real YOLO26n local image analysis, and persistent SQLite records.
  - `DEMO PLAYBACK`: Rotates D-Fire visual sample images while executing **REAL YOLO26n INFERENCE** per frame, rendering dynamic bounding boxes and confidence scores.
