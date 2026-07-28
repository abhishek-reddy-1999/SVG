import math
import re
from typing import Dict, List, Tuple

from .models import AnomalyPrediction, FMEAPrediction, PredictionRequest, PredictionResponse, Severity

CRITICAL_TERMS = {
    "fire", "smoke", "explosion", "leak", "overheat", "overheating", "shutdown",
    "trip", "vibration", "alarm", "fault", "failure", "unsafe", "pressure", "temperature",
}
CAUSE_MAP = [
    (("temperature", "overheat", "thermal"), "Thermal overload", "Equipment damage or forced shutdown", ["blocked cooling", "excess load", "failed fan"]),
    (("vibration", "bearing", "noise"), "Excessive vibration", "Accelerated wear and loss of alignment", ["bearing wear", "imbalance", "loose mounting"]),
    (("pressure", "leak", "flow"), "Process containment or flow deviation", "Reduced throughput or safety exposure", ["seal degradation", "blocked line", "valve malfunction"]),
    (("voltage", "current", "power"), "Electrical supply instability", "Unexpected trip or component stress", ["power quality issue", "loose connection", "overcurrent"]),
]

TELEMETRY_LIMITS: Dict[str, Tuple[float, float]] = {
    "temperature": (0.0, 85.0),
    "pressure": (0.0, 150.0),
    "vibration": (0.0, 4.5),
    "current": (0.0, 100.0),
    "voltage": (200.0, 250.0),
    "humidity": (0.0, 80.0),
}


def _normalize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def _telemetry_score(telemetry: Dict[str, float]) -> Tuple[float, List[str]]:
    if not telemetry:
        return 0.0, []
    scores: List[float] = []
    factors: List[str] = []
    for key, value in telemetry.items():
        low, high = TELEMETRY_LIMITS.get(key.lower(), (None, None))
        if low is None:
            continue
        if value < low:
            distance = min(1.0, (low - value) / max(abs(low), 1.0))
            scores.append(distance)
            factors.append(f"{key} below expected range")
        elif value > high:
            distance = min(1.0, (value - high) / max(abs(high), 1.0))
            scores.append(distance)
            factors.append(f"{key} above expected range")
        else:
            midpoint = (low + high) / 2
            half_range = max((high - low) / 2, 1.0)
            scores.append(max(0.0, abs(value - midpoint) / half_range - 0.65) * 0.35)
    return (max(scores) if scores else 0.0), factors


def predict(request: PredictionRequest) -> PredictionResponse:
    tokens = _normalize(request.user_request)
    matched_terms = sorted(set(tokens).intersection(CRITICAL_TERMS))
    text_score = min(1.0, len(matched_terms) / 4)
    telemetry_score, telemetry_factors = _telemetry_score(request.telemetry)
    anomaly_score = round(min(1.0, 0.45 * text_score + 0.55 * telemetry_score), 3)

    if anomaly_score >= 0.8:
        severity = Severity.critical
    elif anomaly_score >= 0.55:
        severity = Severity.high
    elif anomaly_score >= 0.3:
        severity = Severity.medium
    else:
        severity = Severity.low

    factors = telemetry_factors + [f"request mentions {term}" for term in matched_terms]
    if not factors:
        factors = ["No strong anomaly indicators detected"]

    failure_mode, effect, causes = _classify_failure(tokens, request.telemetry)
    sev = max(1, min(10, math.ceil(anomaly_score * 10) or 1))
    occ = max(1, min(10, 3 + len(telemetry_factors) * 2 + len(matched_terms)))
    det = 4 if request.telemetry else 7
    rpn = sev * occ * det

    return PredictionResponse(
        request_id=request.request_id,
        asset_id=request.asset_id,
        anomaly=AnomalyPrediction(
            is_anomaly=anomaly_score >= 0.5,
            anomaly_score=anomaly_score,
            severity=severity,
            contributing_factors=factors,
        ),
        fmea=FMEAPrediction(
            failure_mode=failure_mode,
            potential_effect=effect,
            potential_causes=causes,
            severity=sev,
            occurrence=occ,
            detection=det,
            rpn=rpn,
            recommended_actions=_actions(severity, failure_mode),
        ),
    )


def _classify_failure(tokens: List[str], telemetry: Dict[str, float]) -> Tuple[str, str, List[str]]:
    joined = " ".join(tokens + list(telemetry.keys()))
    for keywords, mode, effect, causes in CAUSE_MAP:
        if any(keyword in joined for keyword in keywords):
            return mode, effect, causes
    return "Undetermined degradation", "Potential performance loss if condition persists", ["unknown operating change", "insufficient signal coverage"]


def _actions(severity: Severity, failure_mode: str) -> List[str]:
    actions = ["Review recent maintenance and operating history", "Collect confirmatory telemetry for the affected asset"]
    if severity in {Severity.high, Severity.critical}:
        actions.insert(0, "Escalate to maintenance or reliability engineer for immediate triage")
    if "Thermal" in failure_mode:
        actions.append("Inspect cooling path, load profile, and thermal sensors")
    elif "vibration" in failure_mode.lower():
        actions.append("Inspect bearings, mounting, alignment, and balance")
    elif "flow" in failure_mode.lower() or "containment" in failure_mode.lower():
        actions.append("Inspect seals, valves, piping, and flow restrictions")
    return actions
