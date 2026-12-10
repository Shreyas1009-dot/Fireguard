"""FIREGUARD AI - Geospatial Schemas

Defines GeoLocation model with coordinate validation and null-safety handling.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class GeoLocation:
    """Represents spatial location metadata for an incident or sensor."""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    zone_id: Optional[str] = None
    zone_name: Optional[str] = None
    affected_area_ratio: Optional[float] = None

    def __post_init__(self):
        """Validate coordinate bounds if latitude and longitude are supplied."""
        if self.latitude is not None:
            lat = float(self.latitude)
            if lat < -90.0 or lat > 90.0:
                raise ValueError(f"Invalid latitude {lat}. Must be between -90.0 and 90.0.")
            self.latitude = round(lat, 6)

        if self.longitude is not None:
            lon = float(self.longitude)
            if lon < -180.0 or lon > 180.0:
                raise ValueError(f"Invalid longitude {lon}. Must be between -180.0 and 180.0.")
            self.longitude = round(lon, 6)

    @property
    def has_coordinates(self) -> bool:
        """True if both latitude and longitude are valid numbers."""
        return self.latitude is not None and self.longitude is not None

    def to_dict(self) -> dict:
        """Convert location to dictionary representation."""
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "altitude": self.altitude,
            "zone_id": self.zone_id,
            "zone_name": self.zone_name,
            "affected_area_ratio": self.affected_area_ratio,
            "has_coordinates": self.has_coordinates
        }
