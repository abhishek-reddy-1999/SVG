from ml_server.models import PredictionRequest
from ml_server.predictor import predict


def test_predict_flags_high_risk_request_with_bad_telemetry():
    response = predict(
        PredictionRequest(
            request_id="r1",
            asset_id="pump-1",
            user_request="high vibration alarm and pressure fault",
            telemetry={"vibration": 8.0, "pressure": 190.0},
        )
    )

    assert response.request_id == "r1"
    assert response.anomaly.is_anomaly is True
    assert response.anomaly.anomaly_score >= 0.5
    assert response.fmea.rpn == response.fmea.severity * response.fmea.occurrence * response.fmea.detection
    assert response.fmea.recommended_actions


def test_predict_low_risk_for_normal_request():
    response = predict(
        PredictionRequest(
            user_request="routine status check",
            telemetry={"temperature": 40.0, "vibration": 1.0},
        )
    )

    assert response.anomaly.is_anomaly is False
    assert response.anomaly.severity == "low"
