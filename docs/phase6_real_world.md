# FIREGUARD AI — Phase 6: Real-World Monitoring Architecture

## Overview

Phase 6 transforms FIREGUARD from a functional detection prototype into a data-driven
decision-support system that integrates real external fire data, persistent storage,
real visual-source architecture, and honest data labeling.

## System Architecture

```
┌──────────────────────────────────────────────────────────┐
│                  FIREGUARD AI v6.0                       │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ NASA FIRMS   │  │  YOLO26n     │  │  Visual       │  │
│  │ Satellite    │  │  Detection   │  │  Sources      │  │
│  │ Observations │  │  Engine      │  │  Registry     │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬────────┘  │
│         │                 │                  │           │
│         ▼                 ▼                  ▼           │
│  ┌──────────────────────────────────────────────────┐   │
│  │         CORRELATION ENGINE                        │   │
│  │  Spatial (5km) + Temporal (30min) matching        │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                │
│                         ▼                                │
│  ┌──────────────────────────────────────────────────┐   │
│  │     INCIDENT MANAGER (Persistent SQLite)          │   │
│  │  Status lifecycle: DETECTED → VERIFIED →          │   │
│  │  ACKNOWLEDGED → RESPONDING → RESOLVED             │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                │
│           ┌─────────────┼─────────────┐                  │
│           ▼             ▼             ▼                  │
│   ┌──────────┐  ┌──────────┐  ┌──────────────┐         │
│   │ Evidence │  │  Alert   │  │  Health      │         │
│   │ Service  │  │  Service │  │  Monitor     │         │
│   └──────────┘  └──────────┘  └──────────────┘         │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │          FastAPI REST Backend (v6.0)               │   │
│  │  /api/observations | /api/incidents | /api/sources │   │
│  │  /api/evidence | /api/alerts | /api/health         │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │       React Frontend (Real/Demo Mode Toggle)      │   │
│  │  GIS Map | Incident Ledger | Evidence Vault       │   │
│  │  Alert Dashboard | Source Registry | Live Monitor │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## Data Providers

### NASA FIRMS (Fire Information for Resource Management System)

| Property | Value |
|---|---|
| **API** | https://firms.modaps.eosdis.nasa.gov/api/ |
| **Sensors** | VIIRS (SNPP, NOAA-20), MODIS (Terra, Aqua) |
| **Latency** | NRT data ~3 hours from acquisition |
| **Resolution** | 375m (VIIRS), 1km (MODIS) |
| **Authentication** | MAP_KEY via environment variable |
| **Rate Limiting** | Configurable refresh interval (default: 300s) |
| **Data Retention** | 7 days in local SQLite |

### Notification Provider (Twilio)

| Property | Value |
|---|---|
| **Type** | SMS via Twilio REST API |
| **Status** | Optional — requires credentials in .env |
| **Safety** | Only sends to configured test recipients |
| **Deduplication** | By (incident_id, status, recipient) key |

## Data Semantics

### Source Type Labels

Every record carries a `source_type` field:

| Source Type | Meaning |
|---|---|
| `SATELLITE` | External satellite thermal anomaly observation |
| `CAMERA` | Visual detection from registered camera/video source |
| `UPLOAD` | User-uploaded image processed through YOLO |
| `SYSTEM` | Internal system-generated record |
| `DEMO` | Synthetic demonstration data |

### Freshness States

Satellite observations carry a `freshness_status`:

| Status | Age | Meaning |
|---|---|---|
| `FRESH` | < 1 hour | Recent observation |
| `RECENT` | 1-6 hours | Moderately recent |
| `STALE` | 6-24 hours | Aging data, may not reflect current conditions |
| `EXPIRED` | > 24 hours | Historical record only |

## Data Honesty Rules

1. **No fabrication**: Coordinates, timestamps, confidence values, and sensor readings are never fabricated
2. **Source labeling**: Every record carries `source_type` and `is_demo` flags
3. **No false claims**: Satellite observations do NOT automatically constitute "verified" incidents
4. **Secret protection**: API keys never appear in logs, API responses, or frontend code
5. **Availability transparency**: Missing data is shown as "NOT AVAILABLE", not filled with placeholders

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Required for satellite data
FIRMS_MAP_KEY=your_key_here

# Optional for real notifications
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_FROM_NUMBER=...
TWILIO_TEST_TO_NUMBER=...
```

The system operates with whatever is configured:
- No FIRMS key → satellite observations unavailable (clearly shown in UI)
- No Twilio → demo notification mode (alerts logged locally)
- No YOLO checkpoint → mock detection mode

## API Endpoints (Phase 6)

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Basic health check |
| GET | `/api/health/detailed` | Component-level health |
| GET | `/api/system/config` | Public configuration (no secrets) |
| GET | `/api/observations` | List satellite observations |
| GET | `/api/observations/{id}` | Single observation detail |
| POST | `/api/observations/refresh` | Trigger FIRMS data refresh |
| POST | `/api/incidents/from-observation` | Create incident from observation |
| GET | `/api/sources` | List visual sources |
| GET | `/api/sources/{id}` | Source detail |
| PATCH | `/api/sources/{id}` | Enable/disable source |
| GET | `/api/alerts/provider/status` | Notification provider status |

All previous endpoints (`/api/detect`, `/api/analyze`, `/api/incidents`, etc.) are preserved.

## Testing

```bash
# Run all tests (Phase 1-6)
python -m unittest discover tests -v

# Run Phase 6 tests only
python -m unittest tests.test_phase6_firms tests.test_phase6_persistence tests.test_phase6_incidents tests.test_phase6_evidence tests.test_phase6_sources tests.test_phase6_correlation tests.test_phase6_alerts tests.test_phase6_api tests.test_phase6_integration -v

# Frontend build verification
cd frontend && npm run build
```

## Limitations

1. **Satellite latency**: FIRMS NRT data has ~3 hour delay from satellite acquisition
2. **No live camera hardware**: System supports camera registration but no physical cameras are connected
3. **No RTSP streaming**: Real-time camera streaming requires additional infrastructure
4. **Single-node SQLite**: Not designed for multi-process production deployment
5. **No email notifications**: Only SMS (Twilio) and demo channels implemented
6. **Bounding box only**: FIRMS coverage limited to configured geographic area
