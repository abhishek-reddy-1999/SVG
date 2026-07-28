# Anomaly and FMEA ML Server

This repository contains a small FastAPI service that accepts a user request plus optional telemetry, estimates anomaly risk, and returns an FMEA-style failure assessment.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn ml_server.main:app --reload
```

## API

### `GET /health`

Returns service readiness.

### `POST /predict`

Example request:

```json
{
  "request_id": "demo-1",
  "asset_id": "pump-7",
  "user_request": "Pump has high vibration and pressure alarm",
  "telemetry": {
    "vibration": 7.2,
    "pressure": 180
  },
  "context": {
    "line": "A"
  }
}
```

The response includes:

- anomaly classification, score, severity, and contributing factors
- FMEA failure mode, effects, causes, severity, occurrence, detection, RPN, and recommended actions

> The current predictor is a deterministic baseline designed for service integration and validation. Replace `ml_server/predictor.py` with a trained model adapter when production data is available.
