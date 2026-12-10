"""FIREGUARD AI - FIRMS Data Service

Orchestrates FIRMS client, normalization, validation, deduplication, and persistence.
Provides thread-safe refresh with locking to prevent concurrent API calls.
"""

import logging
import threading
import time
from typing import List, Optional, Tuple

from ml.firms.client import FIRMSClient
from ml.firms.repository import ObservationRepository
from ml.firms.schemas import SatelliteObservation

logger = logging.getLogger(__name__)


class FIRMSService:
    """High-level service orchestrating FIRMS data lifecycle."""

    def __init__(
        self,
        client: Optional[FIRMSClient] = None,
        repository: Optional[ObservationRepository] = None
    ):
        self.client = client or FIRMSClient()
        self.repository = repository or ObservationRepository()
        self._refresh_lock = threading.Lock()
        self._last_refresh_time: float = 0

    @property
    def is_configured(self) -> bool:
        return self.client.is_configured

    def refresh(self, force: bool = False, bbox: Optional[str] = None) -> Tuple[int, Optional[str]]:
        """Refresh observations from FIRMS API.
        
        Args:
            force: If True, bypass minimum refresh interval.
            bbox: Optional bounding box override (west,south,east,north).
            
        Returns:
            Tuple of (new_observations_count, error_message)
        """
        if not self.client.is_configured:
            return 0, "FIRMS_MAP_KEY not configured"

        # Check minimum refresh interval
        elapsed = time.time() - self._last_refresh_time
        min_interval = self.client._refresh_seconds
        if not force and elapsed < min_interval:
            remaining = int(min_interval - elapsed)
            return 0, f"Refresh rate limited. Next refresh in {remaining}s"

        # Acquire lock to prevent concurrent refreshes
        acquired = self._refresh_lock.acquire(blocking=False)
        if not acquired:
            return 0, "Refresh already in progress"

        try:
            # Fetch from MODIS and VIIRS sources
            total_new = 0
            last_error = None

            for source in ["MODIS_NRT", "VIIRS_SNPP_NRT"]:
                observations, error = self.client.fetch_observations(source=source, bbox=bbox)
                if error:
                    last_error = error
                    logger.warning("FIRMS %s fetch error: %s", source, error)
                    continue

                if observations:
                    new_count = self.repository.save_batch(observations)
                    total_new += new_count
                    logger.info("FIRMS %s: %d fetched, %d new", source, len(observations), new_count)

            self._last_refresh_time = time.time()

            # Cleanup old observations
            try:
                cleaned = self.repository.cleanup_old()
                if cleaned > 0:
                    logger.info("FIRMS: Cleaned %d expired observations", cleaned)
            except Exception as e:
                logger.warning("FIRMS cleanup error: %s", str(e))

            if total_new > 0:
                return total_new, None
            elif last_error:
                return 0, last_error
            else:
                return 0, None  # No new data but no error

        finally:
            self._refresh_lock.release()

    def get_observations(
        self,
        limit: int = 500,
        hours: Optional[int] = None,
        bbox: Optional[str] = None
    ) -> List[SatelliteObservation]:
        """Retrieve persisted observations with optional bounding box filter."""
        return self.repository.list_recent(limit=limit, hours=hours, bbox=bbox)

    def get_observation(self, observation_id: str) -> Optional[SatelliteObservation]:
        """Retrieve single observation by ID."""
        return self.repository.get_by_id(observation_id)

    def get_observation_count(self, bbox: Optional[str] = None) -> int:
        """Total number of persisted observations, optionally bounded by bbox."""
        return self.repository.count(bbox=bbox)

    def get_status(self) -> dict:
        """Combined service status."""
        return {
            "provider": self.client.get_health_info(),
            "observation_count": self.get_observation_count(),
            "last_refresh_time": time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(self._last_refresh_time)
            ) if self._last_refresh_time > 0 else None,
        }
