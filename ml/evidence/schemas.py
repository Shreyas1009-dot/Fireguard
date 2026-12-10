"""FIREGUARD AI - Evidence & Explainability Schemas

Defines EvidenceRecord model for preserving detection metadata, bounding boxes,
and frame references.

Phase 6: Added source_type, source_id, model_version, latitude, longitude.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class EvidenceRecord:
    """Preserves raw detection bounding boxes, image metadata, and risk scores."""
    evidence_id: str
    incident_id: str
    timestamp: str
    image_ref: str
    bounding_boxes: List[dict]
    fire_confidence: float
    smoke_confidence: float
    risk_score: float
    severity: str
    annotated_image_path: Optional[str] = None
    source_type: str = "SYSTEM"       # SATELLITE, CAMERA, UPLOAD, SYSTEM, DEMO
    source_id: Optional[str] = None
    model_version: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_path: Optional[str] = None  # Persistent path for stored images
    is_demo: bool = True

    def to_dict(self) -> dict:
        """Convert evidence record to standard dictionary."""
        return {
            "evidence_id": self.evidence_id,
            "incident_id": self.incident_id,
            "timestamp": self.timestamp,
            "image_ref": self.image_ref,
            "bounding_boxes": self.bounding_boxes,
            "fire_confidence": float(self.fire_confidence),
            "smoke_confidence": float(self.smoke_confidence),
            "risk_score": float(self.risk_score),
            "severity": self.severity,
            "annotated_image_path": self.annotated_image_path,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "model_version": self.model_version,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "image_path": self.image_path,
            "is_demo": self.is_demo
        }
