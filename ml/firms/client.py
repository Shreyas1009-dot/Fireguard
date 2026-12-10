"""FIREGUARD AI - NASA FIRMS API Client

Retrieves active fire data from NASA FIRMS (Fire Information for Resource Management System).
Uses the official FIRMS MAP_KEY API with proper rate limiting, timeout, and retry handling.

API Documentation: https://firms.modaps.eosdis.nasa.gov/api/

IMPORTANT: The FIRMS_MAP_KEY is read from environment variables only.
It is NEVER logged, printed, returned via API, or exposed to the frontend.
"""

import csv
import io
import logging
import os
import time
import uuid
from typing import Dict, List, Optional, Tuple

from ml.firms.schemas import SatelliteObservation, SOURCE_TYPE_SATELLITE

logger = logging.getLogger(__name__)


class FIRMSClient:
    """HTTP client for NASA FIRMS active fire data API.
    
    Configuration via environment variables:
    - FIRMS_MAP_KEY: API key (required)
    - FIRMS_REFRESH_SECONDS: Minimum seconds between refreshes (default: 300)
    - FIRMS_LOOKBACK_HOURS: Hours of data to retrieve (default: 24, max: 48)
    - FIRMS_BBOX: Bounding box as "west,south,east,north" (default: US West Coast)
    """

    FIRMS_BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
    DEFAULT_BBOX = "-180.0,-90.0,180.0,90.0"  # Default selection: GLOBAL
    DEFAULT_LOOKBACK_HOURS = 24
    DEFAULT_REFRESH_SECONDS = 300
    MAX_RETRIES = 3
    RETRY_BACKOFF_BASE = 2.0
    REQUEST_TIMEOUT = 30

    def __init__(self, map_key: Optional[str] = None):
        raw_key = map_key if map_key is not None else os.environ.get("FIRMS_MAP_KEY", "")
        self._map_key = raw_key.strip()
        self._bbox = os.environ.get("FIRMS_BBOX", self.DEFAULT_BBOX)
        self._lookback_hours = int(os.environ.get("FIRMS_LOOKBACK_HOURS", str(self.DEFAULT_LOOKBACK_HOURS)))
        self._refresh_seconds = int(os.environ.get("FIRMS_REFRESH_SECONDS", str(self.DEFAULT_REFRESH_SECONDS)))

        # Provider health tracking
        self.last_successful_update: Optional[str] = None
        self.last_attempted_update: Optional[str] = None
        self.last_error: Optional[str] = None
        self.total_requests: int = 0
        self.total_failures: int = 0
        self.is_configured: bool = bool(self._map_key and self._map_key.strip())

    @property
    def provider_name(self) -> str:
        return "NASA_FIRMS"

    @property
    def health_status(self) -> str:
        """Current provider health status."""
        if not self.is_configured:
            return "NOT_CONFIGURED"
        if self.last_successful_update is None:
            return "UNKNOWN"
        # Check staleness
        try:
            import calendar
            st = time.strptime(self.last_successful_update[:19], "%Y-%m-%dT%H:%M:%S")
            last_ts = calendar.timegm(st)
            age = time.time() - last_ts
            if age < self._refresh_seconds * 3:
                return "CONNECTED"
            elif age < self._refresh_seconds * 10:
                return "STALE"
            else:
                return "UNAVAILABLE"
        except (ValueError, TypeError):
            return "UNKNOWN"

    def _build_url(self, source: str = "VIIRS_SNPP_NRT", bbox: Optional[str] = None) -> str:
        """Build FIRMS API URL for CSV data retrieval.
        
        IMPORTANT: The API key is embedded in the URL for the HTTP request only.
        It is never logged or returned.
        """
        days = max(1, min(10, self._lookback_hours // 24 or 1))
        active_bbox = bbox.strip() if (bbox and bbox.strip()) else self._bbox
        return f"{self.FIRMS_BASE_URL}/{self._map_key}/{source}/{active_bbox}/{days}"

    def fetch_observations(
        self,
        source: str = "VIIRS_SNPP_NRT",
        bbox: Optional[str] = None
    ) -> Tuple[List[SatelliteObservation], Optional[str]]:
        """Fetch active fire observations from NASA FIRMS.
        
        Args:
            source: FIRMS data source (e.g., "VIIRS_SNPP_NRT", "MODIS_NRT")
            bbox: Optional bounding box override as "west,south,east,north"
            
        Returns:
            Tuple of (observations, error_message)
            error_message is None on success
        """
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.last_attempted_update = now_str
        self.total_requests += 1

        if not self.is_configured:
            error = "FIRMS_MAP_KEY not configured"
            self.last_error = error
            logger.warning("FIRMS client: %s", error)
            return [], error

        url = self._build_url(source, bbox=bbox)
        # Log URL without the key
        safe_url = url.replace(self._map_key, "***REDACTED***")
        logger.info("FIRMS request: %s", safe_url)

        import urllib.request
        import urllib.error

        last_error = None
        for attempt in range(self.MAX_RETRIES):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "FIREGUARD-AI/6.0"})
                with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT) as response:
                    if response.status != 200:
                        last_error = f"HTTP {response.status}"
                        continue

                    raw_data = response.read().decode("utf-8")
                    observations = self._parse_csv(raw_data, source)

                    self.last_successful_update = now_str
                    self.last_error = None
                    logger.info("FIRMS: Retrieved %d observations from %s", len(observations), source)
                    return observations, None

            except urllib.error.HTTPError as e:
                last_error = f"HTTP {e.code}: {e.reason}"
                if e.code == 429:  # Rate limited
                    wait = self.RETRY_BACKOFF_BASE ** (attempt + 2)
                    logger.warning("FIRMS rate limited, waiting %.1fs", wait)
                    time.sleep(wait)
                elif e.code in (401, 403):
                    last_error = "Invalid or expired FIRMS_MAP_KEY"
                    self.last_error = last_error
                    self.total_failures += 1
                    logger.error("FIRMS auth error: %s", last_error)
                    return [], last_error
                else:
                    time.sleep(self.RETRY_BACKOFF_BASE ** attempt)

            except urllib.error.URLError as e:
                last_error = f"Connection error: {str(e.reason)}"
                time.sleep(self.RETRY_BACKOFF_BASE ** attempt)

            except Exception as e:
                last_error = f"Unexpected error: {str(e)}"
                time.sleep(self.RETRY_BACKOFF_BASE ** attempt)

        self.last_error = last_error
        self.total_failures += 1
        logger.error("FIRMS: All %d retries failed: %s", self.MAX_RETRIES, last_error)
        return [], last_error

    def _parse_csv(self, csv_data: str, source: str) -> List[SatelliteObservation]:
        """Parse FIRMS CSV response into SatelliteObservation objects.
        
        Never invents missing values. Optional fields remain None if absent.
        """
        observations = []
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        try:
            reader = csv.DictReader(io.StringIO(csv_data))
        except Exception as e:
            logger.error("FIRMS CSV parse error: %s", str(e))
            return []

        for row in reader:
            try:
                lat = float(row.get("latitude", 0))
                lon = float(row.get("longitude", 0))

                if lat == 0 and lon == 0:
                    continue
                if lat < -90 or lat > 90 or lon < -180 or lon > 180:
                    continue

                # Build observation timestamp
                acq_date = row.get("acq_date", "")
                acq_time_raw = str(row.get("acq_time", "0000")).strip()
                if acq_date and acq_time_raw:
                    acq_time = acq_time_raw.zfill(4)
                    hour = acq_time[:2]
                    minute = acq_time[2:4]
                    observed_at = f"{acq_date}T{hour}:{minute}:00Z"
                else:
                    observed_at = now_str

                # Parse optional numeric fields safely
                def safe_float(key):
                    val = row.get(key)
                    if val is not None and val != "":
                        try:
                            return float(val)
                        except (ValueError, TypeError):
                            pass
                    return None

                confidence_raw = row.get("confidence", None)
                confidence_numeric = None
                if confidence_raw is not None and confidence_raw != "":
                    try:
                        confidence_numeric = float(confidence_raw)
                    except (ValueError, TypeError):
                        pass  # Keep as text (e.g., "nominal", "high")

                obs = SatelliteObservation(
                    observation_id=f"obs_{uuid.uuid4().hex[:12]}",
                    source_provider="NASA_FIRMS",
                    source_type=SOURCE_TYPE_SATELLITE,
                    sensor=row.get("instrument") or source.split("_")[0] if source else None,
                    product=source,
                    latitude=round(lat, 5),
                    longitude=round(lon, 5),
                    observed_at=observed_at,
                    received_at=now_str,
                    confidence=str(confidence_raw) if confidence_raw is not None else None,
                    confidence_numeric=confidence_numeric,
                    frp=safe_float("frp"),
                    brightness=safe_float("brightness") or safe_float("bright_ti4"),
                    bright_ti4=safe_float("bright_ti4"),
                    bright_ti5=safe_float("bright_ti5"),
                    day_night=row.get("daynight") or row.get("day_night"),
                    scan=safe_float("scan"),
                    track=safe_float("track"),
                    satellite=row.get("satellite"),
                    instrument=row.get("instrument"),
                    version=row.get("version"),
                    raw_properties=dict(row),
                )

                observations.append(obs)

            except Exception as e:
                logger.warning("FIRMS: Skipping malformed row: %s", str(e))
                continue

        return observations

    def get_health_info(self) -> dict:
        """Return provider health information (no secrets exposed)."""
        return {
            "provider": self.provider_name,
            "is_configured": self.is_configured,
            "health_status": self.health_status,
            "last_successful_update": self.last_successful_update,
            "last_attempted_update": self.last_attempted_update,
            "last_error": self.last_error,
            "total_requests": self.total_requests,
            "total_failures": self.total_failures,
            "bbox": self._bbox,
            "lookback_hours": self._lookback_hours,
            "refresh_seconds": self._refresh_seconds,
        }
