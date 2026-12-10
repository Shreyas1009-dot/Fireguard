"""FIREGUARD AI - Satellite Observation Repository

SQLite persistence layer for satellite observations with deduplication
and retention management.
"""

import json
import sqlite3
import time
from typing import List, Optional

from ml.firms.schemas import SatelliteObservation


class ObservationRepository:
    """SQLite-backed storage for satellite observations."""

    def __init__(self, db_connection_factory=None, db_path: Optional[str] = None):
        """Initialize repository.
        
        Args:
            db_connection_factory: Callable returning a sqlite3.Connection.
            db_path: Path to SQLite database file. If neither is provided, uses in-memory DB.
        """
        self._get_conn = db_connection_factory
        self._memory_conn: Optional[sqlite3.Connection] = None
        self._db_path = db_path

        if db_connection_factory is None and (db_path is None or db_path == ":memory:"):
            self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._memory_conn.row_factory = sqlite3.Row
            self._init_schema(self._memory_conn)
        elif db_path is not None and db_path != ":memory:":
            import os
            os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else "data", exist_ok=True)
            with sqlite3.connect(self._db_path) as conn:
                self._init_schema(conn)

    def _conn(self) -> sqlite3.Connection:
        if self._memory_conn is not None:
            return self._memory_conn
        if self._get_conn is not None:
            return self._get_conn()
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self, conn):
        conn.execute("""
            CREATE TABLE IF NOT EXISTS satellite_observations (
                observation_id TEXT PRIMARY KEY,
                source_provider TEXT NOT NULL,
                source_type TEXT NOT NULL DEFAULT 'SATELLITE',
                sensor TEXT,
                product TEXT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                observed_at TEXT NOT NULL,
                received_at TEXT NOT NULL,
                confidence TEXT,
                confidence_numeric REAL,
                frp REAL,
                brightness REAL,
                bright_ti4 REAL,
                bright_ti5 REAL,
                day_night TEXT,
                scan REAL,
                track REAL,
                satellite TEXT,
                instrument TEXT,
                version TEXT,
                raw_properties TEXT,
                freshness_status TEXT DEFAULT 'FRESH',
                data_age_seconds REAL DEFAULT 0,
                dedup_key TEXT UNIQUE,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

    def save(self, obs: SatelliteObservation) -> bool:
        """Save observation, returns True if inserted (False if duplicate)."""
        conn = self._conn()
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        raw_json = json.dumps(obs.raw_properties) if obs.raw_properties else "{}"

        try:
            cursor = conn.execute("""
                INSERT OR IGNORE INTO satellite_observations (
                    observation_id, source_provider, source_type, sensor, product,
                    latitude, longitude, observed_at, received_at,
                    confidence, confidence_numeric, frp, brightness,
                    bright_ti4, bright_ti5, day_night, scan, track,
                    satellite, instrument, version, raw_properties,
                    freshness_status, data_age_seconds, dedup_key, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                obs.observation_id, obs.source_provider, obs.source_type,
                obs.sensor, obs.product,
                obs.latitude, obs.longitude, obs.observed_at, obs.received_at,
                obs.confidence, obs.confidence_numeric, obs.frp, obs.brightness,
                obs.bright_ti4, obs.bright_ti5, obs.day_night, obs.scan, obs.track,
                obs.satellite, obs.instrument, obs.version, raw_json,
                obs.freshness_status, obs.data_age_seconds,
                obs.dedup_key, now_str
            ))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.IntegrityError:
            return False

    def save_batch(self, observations: List[SatelliteObservation]) -> int:
        """Save multiple observations, returns count of new (non-duplicate) inserts."""
        inserted = 0
        for obs in observations:
            if self.save(obs):
                inserted += 1
        return inserted

    def get_by_id(self, observation_id: str) -> Optional[SatelliteObservation]:
        """Retrieve a single observation by ID."""
        conn = self._conn()
        cursor = conn.execute(
            "SELECT * FROM satellite_observations WHERE observation_id = ?",
            (observation_id,)
        )
        row = cursor.fetchone()
        return self._row_to_observation(row) if row else None

    def list_recent(
        self,
        limit: int = 500,
        hours: Optional[int] = None,
        bbox: Optional[str] = None
    ) -> List[SatelliteObservation]:
        """List recent observations with optional hours and bounding box filters."""
        conn = self._conn()
        query = "SELECT * FROM satellite_observations WHERE 1=1"
        params = []

        if hours is not None:
            cutoff = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(time.time() - hours * 3600)
            )
            query += " AND observed_at >= ?"
            params.append(cutoff)

        if bbox is not None:
            try:
                parts = [float(x.strip()) for x in bbox.split(",")]
                if len(parts) == 4:
                    west, south, east, north = parts
                    # Check if essentially global
                    is_global = (west <= -179.0 and east >= 179.0 and south <= -89.0 and north >= 89.0)
                    if not is_global:
                        query += " AND latitude >= ? AND latitude <= ?"
                        params.extend([south, north])
                        if west <= east:
                            query += " AND longitude >= ? AND longitude <= ?"
                            params.extend([west, east])
                        else:
                            query += " AND (longitude >= ? OR longitude <= ?)"
                            params.extend([west, east])
            except (ValueError, TypeError):
                pass

        query += " ORDER BY observed_at DESC LIMIT ?"
        params.append(limit)

        cursor = conn.execute(query, params)
        return [self._row_to_observation(r) for r in cursor.fetchall()]

    def count(self, bbox: Optional[str] = None) -> int:
        """Return total observation count, optionally bounded by bbox."""
        conn = self._conn()
        query = "SELECT COUNT(*) FROM satellite_observations WHERE 1=1"
        params = []
        if bbox is not None:
            try:
                parts = [float(x.strip()) for x in bbox.split(",")]
                if len(parts) == 4:
                    west, south, east, north = parts
                    is_global = (west <= -179.0 and east >= 179.0 and south <= -89.0 and north >= 89.0)
                    if not is_global:
                        query += " AND latitude >= ? AND latitude <= ?"
                        params.extend([south, north])
                        if west <= east:
                            query += " AND longitude >= ? AND longitude <= ?"
                            params.extend([west, east])
                        else:
                            query += " AND (longitude >= ? OR longitude <= ?)"
                            params.extend([west, east])
            except (ValueError, TypeError):
                pass
        cursor = conn.execute(query, params)
        return cursor.fetchone()[0]

    def cleanup_old(self, retention_hours: int = 168) -> int:
        """Remove observations older than retention period.
        
        Default retention: 7 days (168 hours).
        """
        conn = self._conn()
        cutoff = time.strftime(
            "%Y-%m-%dT%H:%M:%SZ",
            time.gmtime(time.time() - retention_hours * 3600)
        )
        cursor = conn.execute(
            "DELETE FROM satellite_observations WHERE observed_at < ?",
            (cutoff,)
        )
        conn.commit()
        return cursor.rowcount

    def _row_to_observation(self, row: sqlite3.Row) -> SatelliteObservation:
        """Convert database row to SatelliteObservation."""
        raw_props = {}
        if row["raw_properties"]:
            try:
                raw_props = json.loads(row["raw_properties"])
            except (json.JSONDecodeError, TypeError):
                pass

        obs = SatelliteObservation(
            observation_id=row["observation_id"],
            source_provider=row["source_provider"],
            source_type=row["source_type"],
            sensor=row["sensor"],
            product=row["product"],
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            observed_at=row["observed_at"],
            received_at=row["received_at"],
            confidence=row["confidence"],
            confidence_numeric=float(row["confidence_numeric"]) if row["confidence_numeric"] is not None else None,
            frp=float(row["frp"]) if row["frp"] is not None else None,
            brightness=float(row["brightness"]) if row["brightness"] is not None else None,
            bright_ti4=float(row["bright_ti4"]) if row["bright_ti4"] is not None else None,
            bright_ti5=float(row["bright_ti5"]) if row["bright_ti5"] is not None else None,
            day_night=row["day_night"],
            scan=float(row["scan"]) if row["scan"] is not None else None,
            track=float(row["track"]) if row["track"] is not None else None,
            satellite=row["satellite"],
            instrument=row["instrument"],
            version=row["version"],
            raw_properties=raw_props,
        )
        return obs
