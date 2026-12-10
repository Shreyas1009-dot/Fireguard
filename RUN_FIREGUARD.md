# FIREGUARD AI — Project Runbook & Execution Guide

This guide provides exact, step-by-step instructions for launching and testing FIREGUARD AI from a clean terminal.

---

## 1. Environment & Prerequisites

- **Working Directory**: `c:\projects\fireguard`
- **Operating System**: Windows / Linux / macOS
- **Python**: Python 3.10+ (Dependencies: `fastapi`, `uvicorn`, `python-dotenv`, `httpx`, `pillow`, `torch`, `ultralytics`)
- **Node.js**: Node.js v18+ and `npm` v9+

---

## 2. Environment Configuration (`.env`)

Create or update `C:\projects\fireguard\.env` (you can copy `.env.example`) with the following configuration:

```ini
# NASA FIRMS Active-Fire Satellite API Key
FIRMS_MAP_KEY=<YOUR_NASA_FIRMS_MAP_KEY>
FIRMS_REFRESH_SECONDS=300
FIRMS_LOOKBACK_HOURS=24
FIRMS_BBOX=-180.0,-90.0,180.0,90.0

# Twilio WhatsApp Provider (WhatsApp Only)
TWILIO_ACCOUNT_SID=<YOUR_TWILIO_ACCOUNT_SID>
TWILIO_AUTH_TOKEN=<YOUR_TWILIO_AUTH_TOKEN>
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
TWILIO_WHATSAPP_TO=whatsapp:+<YOUR_TEST_WHATSAPP_NUMBER>
TWILIO_ENABLED=true
TWILIO_TEST_MODE=true

# Security & CORS
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

> [!IMPORTANT]
> To receive WhatsApp alerts on your phone (`TWILIO_WHATSAPP_TO`), join the Twilio WhatsApp Sandbox first by sending the sandbox join code (e.g. `join <code-name>`) to `+1 415 523 8886` on WhatsApp.

---

## 3. Dependency Installation

### Backend (Python)
From `c:\projects\fireguard`:
```bash
python -m pip install -r requirements.txt
```

### Frontend (Node / Vite)
From `c:\projects\fireguard`:
```bash
npm --prefix frontend install
```

---

## 4. Starting the Application

### Step 1: Start Backend API Server
Open a terminal in `c:\projects\fireguard` and run:
```bash
python -m uvicorn ml.api.main:app --reload --host 0.0.0.0 --port 8000
```
- **Backend Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: [http://localhost:8000/api/health](http://localhost:8000/api/health)

### Step 2: Start Frontend Application
Open a second terminal in `c:\projects\fireguard` and run:
```bash
npm --prefix frontend run dev
```
- **Frontend Dashboard URL**: [http://localhost:5173](http://localhost:5173)

---

## 5. Verification & Testing Instructions

### A. Verify Backend Health
Open [http://localhost:8000/api/health/detailed](http://localhost:8000/api/health/detailed) in your browser or curl:
```bash
curl http://localhost:8000/api/health/detailed
```

### B. Test NASA FIRMS Satellite Integration
Open [http://localhost:8000/api/observations](http://localhost:8000/api/observations) to retrieve active satellite observations fetched from NASA FIRMS.

### C. Test WhatsApp Alert Dispatch
To dispatch a controlled WhatsApp test message directly to your phone:
```bash
curl -X POST http://localhost:8000/api/alerts/test-whatsapp
```
Or click the **"SEND WHATSAPP TEST"** button in the **Alerts** tab of the frontend dashboard.

### D. Run Unit Test Suite
From `c:\projects\fireguard`:
```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

### E. Verify Frontend Production Build
From `c:\projects\fireguard`:
```bash
npm --prefix frontend run build
```

---

## 6. Real Data vs Demo Mode Explanation

- **REAL DATA Mode**:
  - Displays real NASA FIRMS active fire satellite thermal anomalies (`🛰` markers).
  - Runs real YOLO26n neural network inference (`ml/models/yolo26n_dfire_best.pt`).
  - Dispatches real WhatsApp test alerts via Twilio REST API.
  - Persists real incidents, evidence, alerts, and sources in SQLite.
- **DEMO PLAYBACK Mode**:
  - Rotates D-Fire dataset visual samples (`AoF01030.jpg`, `AoF00015.jpg`, etc.) for visual demonstration while executing **REAL YOLO26n INFERENCE** per frame.

---

## 7. Shutdown Instructions

1. In the backend terminal: Press `Ctrl+C` to stop the Uvicorn server.
2. In the frontend terminal: Press `Ctrl+C` to stop the Vite dev server.
