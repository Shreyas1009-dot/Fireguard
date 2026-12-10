"""FIREGUARD AI - Visual Source Schemas

Defines data models for camera and video source registry.
"""

from dataclasses import dataclass
from typing import Optional


# Source status constants
SOURCE_STATUS_ONLINE = "ONLINE"
SOURCE_STATUS_OFFLINE = "OFFLINE"
SOURCE_STATUS_STALE = "STALE"
SOURCE_STATUS_UNKNOWN = "UNKNOWN"

# Source type constants
SOURCE_TYPE_AUTHORIZED_CAMERA = "AUTHORIZED_CAMERA"
SOURCE_TYPE_PUBLIC_WILDFIRE_CAMERA = "PUBLIC_WILDFIRE_CAMERA"
SOURCE_TYPE_RTSP = "RTSP"
SOURCE_TYPE_HTTP_MJPEG = "HTTP_MJPEG"
SOURCE_TYPE_WEBCAM = "WEBCAM"
SOURCE_TYPE_LOCAL_CAMERA = "LOCAL_CAMERA"
SOURCE_TYPE_UPLOADED_VIDEO = "UPLOADED_VIDEO"

VALID_SOURCE_TYPES = {
    SOURCE_TYPE_AUTHORIZED_CAMERA,
    SOURCE_TYPE_PUBLIC_WILDFIRE_CAMERA,
    SOURCE_TYPE_RTSP,
    SOURCE_TYPE_HTTP_MJPEG,
    SOURCE_TYPE_WEBCAM,
    SOURCE_TYPE_LOCAL_CAMERA,
    SOURCE_TYPE_UPLOADED_VIDEO,
}


@dataclass
class VisualSource:
    """Represents a registered camera or video source."""
    source_id: str
    source_type: str
    name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: str = SOURCE_STATUS_UNKNOWN
    last_seen: Optional[str] = None
    stream_url: Optional[str] = None
    auth_config: Optional[str] = None  # Stored encrypted/hashed, never exposed
    attribution: Optional[str] = None
    enabled: bool = True
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict:
        """Serialize source (never expose auth_config)."""
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "name": self.name,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "status": self.status,
            "last_seen": self.last_seen,
            "stream_url": self.stream_url,
            "attribution": self.attribution,
            "enabled": self.enabled,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            # auth_config intentionally excluded
        }
