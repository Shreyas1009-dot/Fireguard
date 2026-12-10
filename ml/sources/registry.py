"""FIREGUARD AI - Visual Source Registry

SQLite-backed registry for camera and video sources.
Supports enable/disable, status tracking, and source health monitoring.
"""

import os
import sqlite3
import time
from typing import List, Optional

from ml.sources.schemas import VisualSource, SOURCE_STATUS_UNKNOWN


class SourceRegistry:
    """Manages visual source lifecycle in SQLite."""

    def __init__(self, db_path: str = "data/sources.db"):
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

    def register(self, source: VisualSource) -> VisualSource:
        """Register or update a visual source."""
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if not source.created_at:
            source.created_at = now_str
        source.updated_at = now_str

        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO visual_sources (
                    source_id, source_type, name, latitude, longitude,
                    status, last_seen, stream_url, auth_config, attribution,
                    enabled, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                source.source_id, source.source_type, source.name,
                source.latitude, source.longitude,
                source.status, source.last_seen, source.stream_url,
                source.auth_config, source.attribution,
                1 if source.enabled else 0,
                source.created_at, source.updated_at
            ))
            conn.commit()
        return source

    def get_by_id(self, source_id: str) -> Optional[VisualSource]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM visual_sources WHERE source_id = ?",
                (source_id,)
            )
            row = cursor.fetchone()
            return self._row_to_source(row) if row else None

    def list_all(self, enabled_only: bool = False) -> List[VisualSource]:
        with self._get_connection() as conn:
            if enabled_only:
                cursor = conn.execute(
                    "SELECT * FROM visual_sources WHERE enabled = 1 ORDER BY name"
                )
            else:
                cursor = conn.execute("SELECT * FROM visual_sources ORDER BY name")
            return [self._row_to_source(r) for r in cursor.fetchall()]

    def set_enabled(self, source_id: str, enabled: bool) -> Optional[VisualSource]:
        """Enable or disable a source."""
        source = self.get_by_id(source_id)
        if not source:
            return None
        source.enabled = enabled
        source.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        return self.register(source)

    def update_status(self, source_id: str, status: str, last_seen: Optional[str] = None) -> Optional[VisualSource]:
        """Update source health status."""
        source = self.get_by_id(source_id)
        if not source:
            return None
        source.status = status
        if last_seen:
            source.last_seen = last_seen
        source.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        return self.register(source)

    def count(self) -> int:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM visual_sources")
            return cursor.fetchone()[0]

    def _row_to_source(self, row: sqlite3.Row) -> VisualSource:
        return VisualSource(
            source_id=row["source_id"],
            source_type=row["source_type"],
            name=row["name"],
            latitude=float(row["latitude"]) if row["latitude"] is not None else None,
            longitude=float(row["longitude"]) if row["longitude"] is not None else None,
            status=row["status"] or SOURCE_STATUS_UNKNOWN,
            last_seen=row["last_seen"],
            stream_url=row["stream_url"],
            auth_config=row["auth_config"],
            attribution=row["attribution"],
            enabled=bool(row["enabled"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
