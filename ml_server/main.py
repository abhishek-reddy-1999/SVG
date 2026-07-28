from fastapi import FastAPI

from .models import PredictionRequest, PredictionResponse
from .predictor import predict

app = FastAPI(
    title="Anomaly and FMEA Prediction Server",
    version="0.1.0",
    description="Predicts anomaly risk and generates an FMEA-style assessment from user requests and telemetry.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict", response_model=PredictionResponse)
def predict_anomaly_and_fmea(payload: PredictionRequest) -> PredictionResponse:
    return predict(payload)
