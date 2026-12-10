"""FIREGUARD AI - Centralized SQLite Database Manager

Provides thread-safe SQLite connection management and schema initialization
for all Phase 6 persistent storage tables.

Tables:
- satellite_observations: External fire data from NASA FIRMS etc.
- incidents: Persistent incident records with geospatial provenance
- evidence_records: Detection evidence with frame references
- alerts: Notification dispatch audit log
- visual_sources: Camera/video source registry
"""

import os
import sqlite3
import threading
from typing import Optional


_db_lock = threading.Lock()
_db_instance: Optional['DatabaseManager'] = None


def get_database(db_path: str = "data/fireguard.db") -> 'DatabaseManager':
    """Get or create singleton DatabaseManager instance."""
    global _db_instance
    if _db_instance is None or _db_instance.db_path != db_path:
        with _db_lock:
            if _db_instance is None or _db_instance.db_path != db_path:
                _db_instance = DatabaseManager(db_path=db_path)
    return _db_instance


class DatabaseManager:
    """Centralized SQLite database manager with schema initialization.
    
    Supports both file-based (persistent) and :memory: (testing) modes.
    """

    def __init__(self, db_path: str = "data/fireguard.db"):
        self.db_path = db_path
        self._memory_conn: Optional[sqlite3.Connection] = None
        self._local = threading.local()

        # Ensure data directory exists for file-based DB
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else "data", exist_ok=True)
        else:
            self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._memory_conn.row_factory = sqlite3.Row

        self._init_all_schemas()

    def get_connection(self) -> sqlite3.Connection:
        """Get a thread-local SQLite connection."""
        if self._memory_conn is not None:
            return self._memory_conn

        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path, timeout=10)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn.execute("PRAGMA foreign_keys=ON")
        return self._local.conn

    def _init_all_schemas(self):
        """Create all Phase 6 database tables."""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Satellite observations from external providers
        cursor.execute("""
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

        # Persistent incidents with geospatial provenance
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS incidents_v2 (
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
                evidence_references TEXT NOT NULL DEFAULT '[]',
                source TEXT NOT NULL,
                source_type TEXT DEFAULT 'SYSTEM',
                source_provider TEXT,
                source_observation_id TEXT,
                observed_at TEXT,
                notes TEXT
            )
        """)

        # Persistent evidence records
        cursor.execute("""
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

        # Persistent alert records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alert_records (
                alert_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                recipient_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                channel TEXT DEFAULT 'DEMO_LOG',
                status TEXT DEFAULT 'QUEUED',
                delivery_status TEXT,
                provider_response TEXT,
                delivery_timestamp TEXT,
                is_demo INTEGER DEFAULT 1,
                dedup_key TEXT UNIQUE
            )
        """)

        # Visual source registry
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS visual_sources (
                source_id TEXT PRIMARY KEY,
                source_type TEXT NOT NULL,
                name TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                status TEXT DEFAULT 'UNKNOWN',
                last_seen TEXT,
                stream_url TEXT,
                auth_config TEXT,
                attribution TEXT,
                enabled INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.commit()

    def close(self):
        """Close database connections."""
        if self._memory_conn:
            self._memory_conn.close()
            self._memory_conn = None
        if hasattr(self._local, 'conn') and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


def reset_database_singleton():
    """Reset the singleton for testing purposes."""
    global _db_instance
    if _db_instance:
        _db_instance.close()
    _db_instance = None
