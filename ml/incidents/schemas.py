"""FIREGUARD AI - Incident Management Schemas

Defines Incident data model and status lifecycle states.
Phase 6: Added geospatial coordinates and source provenance fields.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import time
import uuid


# Valid Incident Status Lifecycle States
STATUS_DETECTED = "DETECTED"
STATUS_VERIFIED = "VERIFIED"
STATUS_ACKNOWLEDGED = "ACKNOWLEDGED"
STATUS_RESPONDING = "RESPONDING"
STATUS_RESOLVED = "RESOLVED"

VALID_STATUSES = {
    STATUS_DETECTED,
    STATUS_VERIFIED,
    STATUS_ACKNOWLEDGED,
    STATUS_RESPONDING,
    STATUS_RESOLVED
}

# State Transition Rules Matrix
ALLOWED_TRANSITIONS = {
    STATUS_DETECTED: {STATUS_VERIFIED, STATUS_RESOLVED},
    STATUS_VERIFIED: {STATUS_ACKNOWLEDGED, STATUS_RESPONDING, STATUS_RESOLVED},
    STATUS_ACKNOWLEDGED: {STATUS_RESPONDING, STATUS_RESOLVED},
    STATUS_RESPONDING: {STATUS_RESOLVED},
    STATUS_RESOLVED: set()  # Terminal state
}


@dataclass
class Incident:
    """Persistent incident record representing a detected wildfire emergency.
    
    Phase 6 additions:
    - latitude/longitude for geospatial positioning
    - source_type/source_provider/source_observation_id for provenance
    - observed_at for original observation timestamp
    """
    incident_id: str
    created_at: str
    updated_at: str
    status: str
    severity: str
    risk_score: float
    fire_confidence: float
    smoke_confidence: float
    detection_count: int
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    evidence_references: List[str] = field(default_factory=list)
    source: str = "FIREGUARD_AI_DETECTOR"
    source_type: str = "SYSTEM"       # SATELLITE, CAMERA, UPLOAD, SYSTEM, DEMO
    source_provider: Optional[str] = None
    source_observation_id: Optional[str] = None
    observed_at: Optional[str] = None
    notes: Optional[str] = None

    def validate_transition(self, new_status: str):
        """Validate if transition from current status to new_status is legal."""
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Invalid incident status '{new_status}'. Allowed: {VALID_STATUSES}")
        if new_status not in ALLOWED_TRANSITIONS.get(self.status, set()):
            raise ValueError(
                f"Illegal status transition from '{self.status}' to '{new_status}'. "
                f"Allowed transitions: {list(ALLOWED_TRANSITIONS.get(self.status, []))}"
            )

    def to_dict(self) -> dict:
        """Serialize incident to standard dictionary."""
        return {
            "incident_id": self.incident_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status,
            "severity": self.severity,
            "risk_score": float(self.risk_score),
            "fire_confidence": float(self.fire_confidence),
            "smoke_confidence": float(self.smoke_confidence),
            "detection_count": int(self.detection_count),
            "location": self.location,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "evidence_references": list(self.evidence_references),
            "source": self.source,
            "source_type": self.source_type,
            "source_provider": self.source_provider,
            "source_observation_id": self.source_observation_id,
            "observed_at": self.observed_at,
            "notes": self.notes
        }
