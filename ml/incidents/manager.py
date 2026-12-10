"""FIREGUARD AI - Incident Lifecycle Manager

Converts confirmed FireEvents into persistent Incident records and enforces
legal status transitions across the emergency response lifecycle.

Phase 6: Added create_from_observation() for satellite observation → incident conversion.
"""

import time
import uuid
from typing import List, Optional

from ml.inference.schemas import FireEvent
from ml.incidents.schemas import Incident, STATUS_DETECTED, STATUS_VERIFIED
from ml.incidents.repository import IncidentRepository


class IncidentManager:
    """Orchestrates Incident creation, state transitions, and repository persistence."""

    def __init__(self, repository: Optional[IncidentRepository] = None):
        self.repository = repository or IncidentRepository()

    def create_from_fire_event(
        self,
        fire_event: FireEvent,
        evidence_id: Optional[str] = None
    ) -> Incident:
        """Create and persist a new Incident from a FireEvent."""
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        incident_id = f"inc_{uuid.uuid4().hex[:8]}"

        status = STATUS_VERIFIED if fire_event.status == "CONFIRMED" else STATUS_DETECTED

        evidence_refs = [evidence_id] if evidence_id else []

        incident = Incident(
            incident_id=incident_id,
            created_at=now_str,
            updated_at=now_str,
            status=status,
            severity=fire_event.severity,
            risk_score=fire_event.risk_score,
            fire_confidence=fire_event.fire_confidence,
            smoke_confidence=fire_event.smoke_confidence,
            detection_count=fire_event.detection_count,
            location=fire_event.location,
            evidence_references=evidence_refs,
            source="FIREGUARD_INFERENCE_ENGINE",
            source_type="CAMERA",
            notes=f"Created from FireEvent '{fire_event.event_id}' with status {fire_event.status}"
        )

        return self.repository.save(incident)

    def create_from_observation(
        self,
        observation_id: str,
        source_provider: str,
        latitude: float,
        longitude: float,
        observed_at: str,
        confidence: Optional[float] = None,
        frp: Optional[float] = None,
        location_name: Optional[str] = None,
    ) -> Optional[Incident]:
        """Create a FIREGUARD incident from a satellite observation.
        
        Prevents duplicate incidents for the same observation.
        Initial status is DETECTED (not VERIFIED) since satellite observation
        alone does not constitute visual verification.
        
        Returns None if an incident already exists for this observation.
        """
        # Check for duplicate
        existing = self.repository.find_by_observation_id(observation_id)
        if existing:
            return None

        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        incident_id = f"inc_{uuid.uuid4().hex[:8]}"

        # Estimate risk from satellite confidence (conservative)
        fire_conf = min(1.0, (confidence or 50) / 100.0)
        risk_score = fire_conf * 40.0  # Conservative: satellite alone max 40
        if frp and frp > 0:
            risk_score += min(20.0, frp / 50.0 * 20.0)

        severity = "LOW"
        if risk_score >= 75:
            severity = "CRITICAL"
        elif risk_score >= 50:
            severity = "HIGH"
        elif risk_score >= 25:
            severity = "MODERATE"

        incident = Incident(
            incident_id=incident_id,
            created_at=now_str,
            updated_at=now_str,
            status=STATUS_DETECTED,  # NOT verified — satellite alone
            severity=severity,
            risk_score=round(risk_score, 2),
            fire_confidence=fire_conf,
            smoke_confidence=0.0,
            detection_count=1,
            location=location_name,
            latitude=latitude,
            longitude=longitude,
            evidence_references=[],
            source="SATELLITE_OBSERVATION",
            source_type="SATELLITE",
            source_provider=source_provider,
            source_observation_id=observation_id,
            observed_at=observed_at,
            notes=f"Created from satellite observation {observation_id} ({source_provider})"
        )

        return self.repository.save(incident)

    def update_status(
        self,
        incident_id: str,
        new_status: str,
        notes: Optional[str] = None
    ) -> Incident:
        """Update incident status after validating lifecycle transition rules."""
        incident = self.repository.get_by_id(incident_id)
        if not incident:
            raise KeyError(f"Incident '{incident_id}' not found.")

        # Validate transition matrix
        incident.validate_transition(new_status)

        incident.status = new_status
        incident.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if notes:
            if incident.notes:
                incident.notes += f" | {notes}"
            else:
                incident.notes = notes

        return self.repository.save(incident)

    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Retrieve incident by ID."""
        return self.repository.get_by_id(incident_id)

    def list_incidents(
        self,
        status: Optional[str] = None,
        min_risk_score: Optional[float] = None
    ) -> List[Incident]:
        """List active incidents with optional filters."""
        return self.repository.list_all(status=status, min_risk_score=min_risk_score)
