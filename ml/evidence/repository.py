"""FIREGUARD AI - Evidence Repository

SQLite-backed persistent storage for evidence records.
Phase 6: Replaces in-memory storage for restart persistence.
"""

import json
import os
import sqlite3
import time
from typing import List, Optional

from ml.evidence.schemas import EvidenceRecord


class EvidenceRepository:
    """SQLite-backed storage for evidence records."""

    def __init__(self, db_path: str = "data/evidence.db"):
        self.db_path = db_path
        self._memory_conn: Optional[sqlite3.Connection] = None

        if db_path == ":memory:":
            self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._memory_conn.row_factory = sqlite3.Row
        else:
            os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else "data", exist_ok=True)

        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        if self._memory_conn is not None:
            return self._memory_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS evidence_records (
                    evidence_id TEXT PRIMARY KEY,
                    incident_id TEXT,
                    timestamp TEXT NOT NULL,
                    image_ref TEXT,
                    image_path TEXT,
                    bounding_boxes TEXT DEFAULT '[]',
                    fire_confidence REAL DEFAULT 0.0,
                    smoke_confidence REAL DEFAULT 0.0,
                    risk_score REAL DEFAULT 0.0,
                    severity TEXT,
                    annotated_image_path TEXT,
                    source_type TEXT DEFAULT 'SYSTEM',
                    source_id TEXT,
                    model_version TEXT,
                    latitude REAL,
                    longitude REAL,
                    is_demo INTEGER DEFAULT 1
                )
            """)
            conn.commit()

    def save(self, record: EvidenceRecord) -> EvidenceRecord:
        """Persist evidence record."""
        bbox_json = json.dumps(record.bounding_boxes)
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO evidence_records (
                    evidence_id, incident_id, timestamp, image_ref, image_path,
                    bounding_boxes, fire_confidence, smoke_confidence, risk_score,
                    severity, annotated_image_path, source_type, source_id,
                    model_version, latitude, longitude, is_demo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.evidence_id, record.incident_id, record.timestamp,
                record.image_ref, record.image_path, bbox_json,
                record.fire_confidence, record.smoke_confidence, record.risk_score,
                record.severity, record.annotated_image_path,
                record.source_type, record.source_id, record.model_version,
                record.latitude, record.longitude,
                1 if record.is_demo else 0
            ))
            conn.commit()
        return record

    def get_by_id(self, evidence_id: str) -> Optional[EvidenceRecord]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM evidence_records WHERE evidence_id = ?",
                (evidence_id,)
            )
            row = cursor.fetchone()
            return self._row_to_record(row) if row else None

    def list_all(self) -> List[EvidenceRecord]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM evidence_records ORDER BY timestamp DESC"
            )
            return [self._row_to_record(r) for r in cursor.fetchall()]

    def list_for_incident(self, incident_id: str) -> List[EvidenceRecord]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM evidence_records WHERE incident_id = ? ORDER BY timestamp DESC",
                (incident_id,)
            )
            return [self._row_to_record(r) for r in cursor.fetchall()]

    def _row_to_record(self, row: sqlite3.Row) -> EvidenceRecord:
        bboxes = []
        if row["bounding_boxes"]:
            try:
                bboxes = json.loads(row["bounding_boxes"])
            except (json.JSONDecodeError, TypeError):
                pass

        return EvidenceRecord(
            evidence_id=row["evidence_id"],
            incident_id=row["incident_id"],
            timestamp=row["timestamp"],
            image_ref=row["image_ref"] or "",
            image_path=row["image_path"],
            bounding_boxes=bboxes,
            fire_confidence=float(row["fire_confidence"]),
            smoke_confidence=float(row["smoke_confidence"]),
            risk_score=float(row["risk_score"]),
            severity=row["severity"],
            annotated_image_path=row["annotated_image_path"],
            source_type=row["source_type"] or "SYSTEM",
            source_id=row["source_id"],
            model_version=row["model_version"],
            latitude=float(row["latitude"]) if row["latitude"] is not None else None,
            longitude=float(row["longitude"]) if row["longitude"] is not None else None,
            is_demo=bool(row["is_demo"])
        )
