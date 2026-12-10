"""FIREGUARD AI - Phase 4.6 Geospatial Layer Unit Tests

Tests coordinate validation, null location handling, zone assignment,
and Haversine distance calculations.
"""

import unittest
from ml.geospatial.schemas import GeoLocation
from ml.geospatial.zones import ZoneManager


class TestPhase4Geospatial(unittest.TestCase):

    def test_01_coordinate_validation(self):
        """Verify coordinate validation for latitude and longitude bounds."""
        # Valid coordinates
        loc = GeoLocation(latitude=37.5, longitude=-122.1)
        self.assertTrue(loc.has_coordinates)
        self.assertEqual(loc.latitude, 37.5)
        self.assertEqual(loc.longitude, -122.1)

        # Invalid latitude (> 90.0)
        with self.assertRaises(ValueError):
            GeoLocation(latitude=95.0, longitude=-122.1)

        # Invalid longitude (< -180.0)
        with self.assertRaises(ValueError):
            GeoLocation(latitude=37.5, longitude=-190.0)

    def test_02_null_location_handling(self):
        """Verify null location handling when GPS coordinates are omitted."""
        loc_null = GeoLocation()
        self.assertFalse(loc_null.has_coordinates)
        self.assertIsNone(loc_null.latitude)
        self.assertIsNone(loc_null.longitude)

        d = loc_null.to_dict()
        self.assertFalse(d["has_coordinates"])

    def test_03_zone_assignment(self):
        """Verify assignment of spatial zones based on coordinates."""
        zm = ZoneManager()
        loc = GeoLocation(latitude=37.5, longitude=-122.0)
        loc_assigned = zm.assign_zone(loc)

        self.assertEqual(loc_assigned.zone_id, "zone_north")
        self.assertEqual(loc_assigned.zone_name, "North Forest Reserve")

    def test_04_haversine_distance_calculation(self):
        """Verify Haversine distance calculation between two points."""
        # Distance between San Francisco (37.7749, -122.4194) and San Jose (37.3382, -121.8863) ~ 67-70 km
        dist_km = ZoneManager.calculate_haversine_distance(37.7749, -122.4194, 37.3382, -121.8863)
        self.assertGreater(dist_km, 60.0)
        self.assertLess(dist_km, 75.0)


if __name__ == "__main__":
    unittest.main()
