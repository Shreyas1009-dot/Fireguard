"""FIREGUARD AI - Data Schemas for Inference Architecture

Defines standard structured dataclasses for object detections, detector outputs,
and system-wide fire event records.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Detection:
    """Represents a single object bounding box detection from YOLO26n."""
    class_id: int
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float

    def to_dict(self) -> dict:
        """Convert detection to a standard dictionary."""
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": round(float(self.confidence), 4),
            "x1": round(float(self.x1), 2),
            "y1": round(float(self.y1), 2),
            "x2": round(float(self.x2), 2),
            "y2": round(float(self.y2), 2),
        }


@dataclass
class DetectionResult:
    """Encapsulates all detections and metadata for a single frame/image."""
    detections: List[Detection] = field(default_factory=list)
    image_height: Optional[int] = None
    image_width: Optional[int] = None
    inference_time_ms: float = 0.0

    @property
    def has_fire(self) -> bool:
        """True if at least one fire detection is present."""
        return any(d.class_id == 0 for d in self.detections)

    @property
    def has_smoke(self) -> bool:
        """True if at least one smoke detection is present."""
        return any(d.class_id == 1 for d in self.detections)

    @property
    def max_fire_confidence(self) -> float:
        """Highest confidence score among fire detections."""
        fire_confs = [d.confidence for d in self.detections if d.class_id == 0]
        return max(fire_confs) if fire_confs else 0.0

    @property
    def max_smoke_confidence(self) -> float:
        """Highest confidence score among smoke detections."""
        smoke_confs = [d.confidence for d in self.detections if d.class_id == 1]
        return max(smoke_confs) if smoke_confs else 0.0


@dataclass
class FireEvent:
    """Structured representation of a confirmed or active fire event state."""
    event_id: str
    timestamp: str
    fire_detected: bool
    fire_confidence: float
    smoke_confidence: float
    severity: str
    risk_score: float
    detection_count: int
    location: Optional[str] = None
    status: str = "UNCONFIRMED"
