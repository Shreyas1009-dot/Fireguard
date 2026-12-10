"""FIREGUARD AI - Evidence Management Service

Stores and manages detection evidence records without data fabrication.
Phase 6: Uses SQLite-backed EvidenceRepository for persistent storage.
Safe file upload handling with filename sanitization.
"""

import os
import re
import time
import uuid
from typing import Dict, List, Optional

from ml.inference.schemas import DetectionResult, FireEvent
from ml.evidence.schemas import EvidenceRecord
from ml.evidence.repository import EvidenceRepository

# Maximum upload file size: 20MB
MAX_UPLOAD_SIZE = 20 * 1024 * 1024
EVIDENCE_UPLOAD_DIR = "data/evidence_uploads"


def _sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    # Remove path separators and dangerous characters
    safe = re.sub(r'[^\w\-.]', '_', os.path.basename(filename))
    # Limit length
    if len(safe) > 200:
        name, ext = os.path.splitext(safe)
        safe = name[:190] + ext
    return safe


class EvidenceService:
    """Manages creation and retrieval of incident evidence records.
    
    Phase 6: Uses persistent SQLite storage via EvidenceRepository.
    """

    def __init__(self, repository: Optional[EvidenceRepository] = None):
        self._repo = repository or EvidenceRepository()
        # Keep in-memory fallback for backward compatibility
        self._store: Dict[str, EvidenceRecord] = {}
        self._use_repo = repository is not None

    def create_evidence(
        self,
        incident_id: str,
        detection_result: DetectionResult,
        fire_event: FireEvent,
        image_ref: Optional[str] = None,
        annotated_image_path: Optional[str] = None,
        source_type: str = "SYSTEM",
        source_id: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
    ) -> EvidenceRecord:
        """Create and record evidence from a DetectionResult and FireEvent."""
        evidence_id = f"ev_{uuid.uuid4().hex[:8]}"
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        bboxes = [d.to_dict() for d in detection_result.detections]

        record = EvidenceRecord(
            evidence_id=evidence_id,
            incident_id=incident_id,
            timestamp=now_str,
            image_ref=image_ref or "frame_input_stream",
            bounding_boxes=bboxes,
            fire_confidence=fire_event.fire_confidence,
            smoke_confidence=fire_event.smoke_confidence,
            risk_score=fire_event.risk_score,
            severity=fire_event.severity,
            annotated_image_path=annotated_image_path,
            source_type=source_type,
            source_id=source_id,
            model_version="yolo26n_dfire_best",
            latitude=latitude,
            longitude=longitude,
            is_demo=False
        )

        if self._use_repo:
            self._repo.save(record)
        self._store[evidence_id] = record
        return record

    def save_uploaded_image(self, file_bytes: bytes, filename: str) -> Optional[str]:
        """Save uploaded image to evidence directory with sanitized filename.
        
        Returns persistent file path or None if validation fails.
        """
        if len(file_bytes) > MAX_UPLOAD_SIZE:
            return None

        safe_name = _sanitize_filename(filename)
        unique_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"

        os.makedirs(EVIDENCE_UPLOAD_DIR, exist_ok=True)
        filepath = os.path.join(EVIDENCE_UPLOAD_DIR, unique_name)

        with open(filepath, "wb") as f:
            f.write(file_bytes)

        return filepath

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceRecord]:
        """Retrieve evidence record by ID."""
        if self._use_repo:
            return self._repo.get_by_id(evidence_id)
        return self._store.get(evidence_id)

    def list_evidence_for_incident(self, incident_id: str) -> List[EvidenceRecord]:
        """List all evidence records associated with an incident."""
        if self._use_repo:
            return self._repo.list_for_incident(incident_id)
        return [
            rec for rec in self._store.values()
            if rec.incident_id == incident_id
        ]

    def get_all_evidence(self) -> List[EvidenceRecord]:
        """Return all evidence records, sorted by timestamp descending."""
        if self._use_repo:
            return self._repo.list_all()
        records = list(self._store.values())
        records.sort(key=lambda r: r.timestamp, reverse=True)
        return records
