"""FIREGUARD AI - Satellite Observation Schemas

Defines normalized data models for external active-fire observations.
A satellite observation is NOT automatically a confirmed wildfire or YOLO detection.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
import calendar
import time
import uuid


# Source type constants
SOURCE_TYPE_SATELLITE = "SATELLITE"
SOURCE_TYPE_CAMERA = "CAMERA"
SOURCE_TYPE_UPLOAD = "UPLOAD"
SOURCE_TYPE_SYSTEM = "SYSTEM"
SOURCE_TYPE_DEMO = "DEMO"

# Freshness status constants
FRESHNESS_FRESH = "FRESH"        # < 1 hour old
FRESHNESS_RECENT = "RECENT"      # 1-6 hours old
FRESHNESS_STALE = "STALE"        # 6-24 hours old
FRESHNESS_EXPIRED = "EXPIRED"    # > 24 hours old


def _calculate_freshness(observed_at: str) -> tuple:
    """Calculate freshness status and age in seconds from observed_at timestamp.
    
    Returns:
        Tuple of (freshness_status, data_age_seconds)
    """
    try:
        # Parse ISO format timestamp in UTC
        observed_ts = calendar.timegm(time.strptime(observed_at[:19], "%Y-%m-%dT%H:%M:%S"))
        now_ts = time.time()
        age_seconds = max(0, now_ts - observed_ts)
        
        if age_seconds < 3600:
            return FRESHNESS_FRESH, age_seconds
        elif age_seconds < 21600:
            return FRESHNESS_RECENT, age_seconds
        elif age_seconds < 86400:
            return FRESHNESS_STALE, age_seconds
        else:
            return FRESHNESS_EXPIRED, age_seconds
    except (ValueError, TypeError):
        return FRESHNESS_STALE, 0.0


@dataclass
class SatelliteObservation:
    """Normalized satellite active-fire observation from an external provider.
    
    A satellite observation represents a thermal anomaly detected by a satellite sensor.
    It is NOT automatically:
    - A confirmed wildfire
    - A YOLO detection
    - A ground-truth label
    - A verified incident
    """
    observation_id: str
    source_provider: str            # e.g., "NASA_FIRMS"
    source_type: str = SOURCE_TYPE_SATELLITE
    sensor: Optional[str] = None    # e.g., "MODIS", "VIIRS"
    product: Optional[str] = None   # e.g., "MODIS_NRT", "VIIRS_SNPP_NRT"
    latitude: float = 0.0
    longitude: float = 0.0
    observed_at: str = ""           # ISO 8601 timestamp of satellite observation
    received_at: str = ""           # ISO 8601 timestamp of data retrieval
    confidence: Optional[str] = None       # Provider-reported confidence (text, e.g., "nominal", "high")
    confidence_numeric: Optional[float] = None  # Numeric confidence 0-100 if available
    frp: Optional[float] = None     # Fire Radiative Power (MW)
    brightness: Optional[float] = None  # Brightness temperature (K)
    bright_ti4: Optional[float] = None  # VIIRS I-4 channel brightness temp
    bright_ti5: Optional[float] = None  # VIIRS I-5 channel brightness temp
    day_night: Optional[str] = None  # "D" or "N"
    scan: Optional[float] = None     # Scan pixel size
    track: Optional[float] = None    # Track pixel size
    satellite: Optional[str] = None  # e.g., "Terra", "Aqua", "N20"
    instrument: Optional[str] = None # e.g., "MODIS", "VIIRS"
    version: Optional[str] = None
    raw_properties: Optional[Dict[str, Any]] = field(default_factory=dict)
    freshness_status: str = FRESHNESS_FRESH
    data_age_seconds: float = 0.0

    def __post_init__(self):
        """Calculate freshness on creation."""
        if self.observed_at:
            self.freshness_status, self.data_age_seconds = _calculate_freshness(self.observed_at)

    def update_freshness(self):
        """Recalculate freshness status based on current time."""
        if self.observed_at:
            self.freshness_status, self.data_age_seconds = _calculate_freshness(self.observed_at)

    @property
    def dedup_key(self) -> str:
        """Generate deduplication key from provider, coordinates, and observation time."""
        lat_r = round(self.latitude, 4)
        lon_r = round(self.longitude, 4)
        return f"{self.source_provider}:{lat_r}:{lon_r}:{self.observed_at[:16]}"

    def to_dict(self) -> dict:
        """Serialize observation to dictionary."""
        self.update_freshness()
        return {
            "observation_id": self.observation_id,
            "source_provider": self.source_provider,
            "source_type": self.source_type,
            "sensor": self.sensor,
            "product": self.product,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "observed_at": self.observed_at,
            "received_at": self.received_at,
            "confidence": self.confidence,
            "confidence_numeric": self.confidence_numeric,
            "frp": self.frp,
            "brightness": self.brightness,
            "bright_ti4": self.bright_ti4,
            "bright_ti5": self.bright_ti5,
            "day_night": self.day_night,
            "scan": self.scan,
            "track": self.track,
            "satellite": self.satellite,
            "instrument": self.instrument,
            "version": self.version,
            "freshness_status": self.freshness_status,
            "data_age_seconds": round(self.data_age_seconds, 1),
        }
