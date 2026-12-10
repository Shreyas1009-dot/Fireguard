"""FIREGUARD AI - Geospatial Zone Manager

Provides lightweight spatial zone assignment and Haversine distance calculations.
"""

import math
from dataclasses import dataclass
from typing import List, Optional
from ml.geospatial.schemas import GeoLocation


@dataclass
class Zone:
    """Bounding box spatial monitoring zone."""
    zone_id: str
    zone_name: str
    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float

    def contains(self, lat: float, lon: float) -> bool:
        """True if (lat, lon) falls inside zone bounding box."""
        return self.min_lat <= lat <= self.max_lat and self.min_lon <= lon <= self.max_lon


class ZoneManager:
    """Manages spatial zones and calculates geodetic distances."""

    def __init__(self, zones: Optional[List[Zone]] = None):
        self.zones: List[Zone] = zones or [
            Zone("zone_north", "North Forest Reserve", 37.0, 38.0, -122.5, -121.5),
            Zone("zone_south", "South Ridge Sector", 36.0, 37.0, -122.5, -121.5),
            Zone("zone_east", "East Valley Canopy", 36.5, 37.5, -121.5, -120.5)
        ]

    def assign_zone(self, location: GeoLocation) -> GeoLocation:
        """Assign matching zone_id and zone_name to GeoLocation if coordinates are present."""
        if not location.has_coordinates:
            return location

        for z in self.zones:
            if z.contains(location.latitude, location.longitude):
                location.zone_id = z.zone_id
                location.zone_name = z.zone_name
                break

        return location

    @staticmethod
    def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculates great-circle distance between two points on Earth in kilometers."""
        r = 6371.0  # Earth radius in kilometers

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = (
            math.sin(delta_phi / 2.0) ** 2 +
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
        )
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return round(r * c, 3)
