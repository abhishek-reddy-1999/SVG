from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
import importlib.util


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


if importlib.util.find_spec("pydantic"):
    from pydantic import BaseModel, Field

    class PredictionRequest(BaseModel):
        request_id: Optional[str] = Field(default=None, description="Caller supplied trace id")
        asset_id: Optional[str] = Field(default=None, description="Equipment or process identifier")
        user_request: str = Field(..., min_length=1, description="Natural-language operating concern")
        telemetry: Dict[str, float] = Field(default_factory=dict, description="Numeric signal values")
        context: Dict[str, str] = Field(default_factory=dict, description="Optional metadata")

    class AnomalyPrediction(BaseModel):
        is_anomaly: bool
        anomaly_score: float = Field(..., ge=0, le=1)
        severity: Severity
        contributing_factors: List[str]

    class FMEAPrediction(BaseModel):
        failure_mode: str
        potential_effect: str
        potential_causes: List[str]
        severity: int = Field(..., ge=1, le=10)
        occurrence: int = Field(..., ge=1, le=10)
        detection: int = Field(..., ge=1, le=10)
        rpn: int
        recommended_actions: List[str]

    class PredictionResponse(BaseModel):
        request_id: Optional[str]
        asset_id: Optional[str]
        anomaly: AnomalyPrediction
        fmea: FMEAPrediction
else:
    @dataclass
    class PredictionRequest:
        user_request: str
        request_id: Optional[str] = None
        asset_id: Optional[str] = None
        telemetry: Dict[str, float] = field(default_factory=dict)
        context: Dict[str, str] = field(default_factory=dict)

    @dataclass
    class AnomalyPrediction:
        is_anomaly: bool
        anomaly_score: float
        severity: Severity
        contributing_factors: List[str]

    @dataclass
    class FMEAPrediction:
        failure_mode: str
        potential_effect: str
        potential_causes: List[str]
        severity: int
        occurrence: int
        detection: int
        rpn: int
        recommended_actions: List[str]

    @dataclass
    class PredictionResponse:
        request_id: Optional[str]
        asset_id: Optional[str]
        anomaly: AnomalyPrediction
        fmea: FMEAPrediction
