"""FIREGUARD AI - SQLite Incident Repository

Provides thread-safe local persistence for incidents using SQLite.
Phase 6: Uses file-based SQLite for restart persistence. Supports geospatial
and provenance fields. Backward compatible with in-memory mode for tests.
"""

import json
import sqlite3
import time
from typing import List, Optional

from ml.incidents.schemas import Incident


class IncidentRepository:
    """Decoupled SQLite storage layer for Incident records.
    
    Phase 6: Default db_path changed to file-based for persistence.
    """

    def __init__(self, db_path: str = "data/incidents.db"):
        self.db_path = db_path
        self._memory_conn: Optional[sqlite3.Connection] = None
        if self.db_path == ":memory:":
            self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._memory_conn.row_factory = sqlite3.Row
        else:
            import os
            os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else "data", exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Helper to return sqlite3 connection (shared for :memory:, new for file)."""
        if self._memory_conn is not None:
            return self._memory_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Create incidents table schema if it does not exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    fire_confidence REAL NOT NULL,
                    smoke_confidence REAL NOT NULL,
                    detection_count INTEGER NOT NULL,
                    location TEXT,
                    latitude REAL,
                    longitude REAL,
                    evidence_references TEXT NOT NULL,
                    source TEXT NOT NULL,
                    source_type TEXT DEFAULT 'SYSTEM',
                    source_provider TEXT,
                    source_observation_id TEXT,
                    observed_at TEXT,
                    notes TEXT
                )
            """)
            conn.commit()

            # Migration: add new columns if upgrading from Phase 4/5 schema
            try:
                cursor.execute("SELECT latitude FROM incidents LIMIT 1")
            except sqlite3.OperationalError:
                for col_def in [
                    "latitude REAL",
                    "longitude REAL",
                    "source_type TEXT DEFAULT 'SYSTEM'",
                    "source_provider TEXT",
                    "source_observation_id TEXT",
                    "observed_at TEXT",
                ]:
                    try:
                        cursor.execute(f"ALTER TABLE incidents ADD COLUMN {col_def}")
                    except sqlite3.OperationalError:
                        pass
                conn.commit()

    def save(self, incident: Incident) -> Incident:
        """Persist a new incident record."""
        evidence_json = json.dumps(incident.evidence_references)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO incidents (
                    incident_id, created_at, updated_at, status, severity,
                    risk_score, fire_confidence, smoke_confidence, detection_count,
                    location, latitude, longitude, evidence_references, source,
                    source_type, source_provider, source_observation_id,
                    observed_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                incident.incident_id,
                incident.created_at,
                incident.updated_at,
                incident.status,
                incident.severity,
                incident.risk_score,
                incident.fire_confidence,
                incident.smoke_confidence,
                incident.detection_count,
                incident.location,
                incident.latitude,
                incident.longitude,
                evidence_json,
                incident.source,
                incident.source_type,
                incident.source_provider,
                incident.source_observation_id,
                incident.observed_at,
                incident.notes
            ))
            conn.commit()
        return incident

    def get_by_id(self, incident_id: str) -> Optional[Incident]:
        """Retrieve an incident by its unique ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_incident(row)
        return None

    def find_by_observation_id(self, observation_id: str) -> Optional[Incident]:
        """Find incident created from a specific source observation."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM incidents WHERE source_observation_id = ?",
                (observation_id,)
            )
            row = cursor.fetchone()
            if row:
                return self._row_to_incident(row)
        return None

    def list_all(
        self,
        status: Optional[str] = None,
        min_risk_score: Optional[float] = None
    ) -> List[Incident]:
        """Retrieve incidents with optional status and risk filters."""
        query = "SELECT * FROM incidents WHERE 1=1"
        params = []

        if status:
            query += " AND status = ?"
            params.append(status)
        if min_risk_score is not None:
            query += " AND risk_score >= ?"
            params.append(float(min_risk_score))

        query += " ORDER BY created_at DESC"

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_incident(r) for r in rows]

    def _row_to_incident(self, row: sqlite3.Row) -> Incident:
        """Helper to convert sqlite3.Row to Incident object."""
        evidence_refs = json.loads(row["evidence_references"]) if row["evidence_references"] else []

        # Safe access for new columns (backward compatible)
        def safe_get(key, default=None):
            try:
                val = row[key]
                return val if val is not None else default
            except (IndexError, KeyError):
                return default

        return Incident(
            incident_id=row["incident_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            status=row["status"],
            severity=row["severity"],
            risk_score=float(row["risk_score"]),
            fire_confidence=float(row["fire_confidence"]),
            smoke_confidence=float(row["smoke_confidence"]),
            detection_count=int(row["detection_count"]),
            location=row["location"],
            latitude=float(row["latitude"]) if safe_get("latitude") is not None else None,
            longitude=float(row["longitude"]) if safe_get("longitude") is not None else None,
            evidence_references=evidence_refs,
            source=row["source"],
            source_type=safe_get("source_type", "SYSTEM"),
            source_provider=safe_get("source_provider"),
            source_observation_id=safe_get("source_observation_id"),
            observed_at=safe_get("observed_at"),
            notes=row["notes"]
        )
