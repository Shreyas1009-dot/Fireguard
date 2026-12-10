"""FIREGUARD AI - Deterministic Emergency Risk Engine

Calculates composite risk scores (0–100) and severity levels based on multi-factor heuristics.

DISCLAIMER:
IMPORTANT: This is a project/demo risk heuristic, NOT a scientifically validated wildfire spread prediction model.
"""

import time
import uuid
from typing import Dict, Optional, Tuple
from ml.inference.schemas import FireEvent


class RiskEngine:
    """Transparent and deterministic risk score & severity evaluator.
    
    Weights:
    - Fire Confidence Component (0–50 pts): fire_confidence * 50
    - Smoke Confidence Component (0–20 pts): smoke_confidence * 20
    - Persistence Count Component (0–20 pts): min(persistence_count / 5, 1.0) * 20
    - Affected Area Component (0–10 pts): min(affected_area_ratio / 0.20, 1.0) * 10
    
    Severity Thresholds:
    - LOW: 0.0 <= score < 25.0
    - MODERATE: 25.0 <= score < 50.0
    - HIGH: 50.0 <= score < 75.0
    - CRITICAL: 75.0 <= score <= 100.0
    
    IMPORTANT: This is a project/demo risk heuristic, NOT a scientifically validated wildfire spread prediction model.
    """

    # Severity Threshold Definitions
    SEVERITY_LOW = "LOW"
    SEVERITY_MODERATE = "MODERATE"
    SEVERITY_HIGH = "HIGH"
    SEVERITY_CRITICAL = "CRITICAL"

    def calculate_risk(
        self,
        fire_confidence: float,
        smoke_confidence: float,
        persistence_count: int,
        affected_area_ratio: float = 0.0
    ) -> Tuple[float, str]:
        """Calculates numerical risk score (0–100) and severity level.
        
        Args:
            fire_confidence: Highest fire detection confidence [0.0, 1.0].
            smoke_confidence: Highest smoke detection confidence [0.0, 1.0].
            persistence_count: Number of consecutive qualifying frames.
            affected_area_ratio: Ratio of bounding box area to frame area [0.0, 1.0].
            
        Returns:
            Tuple of (risk_score: float, severity: str).
        """
        # Clamp inputs
        fire_conf = max(0.0, min(1.0, float(fire_confidence)))
        smoke_conf = max(0.0, min(1.0, float(smoke_confidence)))
        p_count = max(0, int(persistence_count))
        area_ratio = max(0.0, min(1.0, float(affected_area_ratio)))

        # 1. Fire Confidence score (max 50)
        fire_score = fire_conf * 50.0

        # 2. Smoke Confidence score (max 20)
        smoke_score = smoke_conf * 20.0

        # 3. Temporal Persistence score (max 20)
        persistence_score = min(p_count / 5.0, 1.0) * 20.0

        # 4. Affected Area score (max 10)
        area_score = min(area_ratio / 0.20, 1.0) * 10.0

        raw_score = fire_score + smoke_score + persistence_score + area_score
        risk_score = round(max(0.0, min(100.0, raw_score)), 2)

        # Map score to severity category
        if risk_score < 25.0:
            severity = self.SEVERITY_LOW
        elif risk_score < 50.0:
            severity = self.SEVERITY_MODERATE
        elif risk_score < 75.0:
            severity = self.SEVERITY_HIGH
        else:
            severity = self.SEVERITY_CRITICAL

        return risk_score, severity

    def create_fire_event(
        self,
        fire_confidence: float,
        smoke_confidence: float,
        persistence_count: int,
        detection_count: int,
        is_confirmed: bool,
        affected_area_ratio: float = 0.0,
        location: Optional[str] = None,
        event_id: Optional[str] = None
    ) -> FireEvent:
        """Helper to compute risk and instantiate a structured FireEvent record."""
        risk_score, severity = self.calculate_risk(
            fire_confidence=fire_confidence,
            smoke_confidence=smoke_confidence,
            persistence_count=persistence_count,
            affected_area_ratio=affected_area_ratio
        )

        fire_detected = (fire_confidence > 0.0) or (persistence_count > 0)
        status = "CONFIRMED" if is_confirmed else ("UNCONFIRMED" if fire_detected else "NONE")

        return FireEvent(
            event_id=event_id or f"evt_{uuid.uuid4().hex[:8]}",
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            fire_detected=fire_detected,
            fire_confidence=round(float(fire_confidence), 4),
            smoke_confidence=round(float(smoke_confidence), 4),
            severity=severity,
            risk_score=risk_score,
            detection_count=detection_count,
            location=location,
            status=status
        )
