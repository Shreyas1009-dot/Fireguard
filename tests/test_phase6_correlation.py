"""FIREGUARD AI - Phase 6 Correlation Engine Tests"""

import unittest
from ml.correlation.engine import CorrelationEngine


class TestCorrelationEngine(unittest.TestCase):

    def setUp(self):
        self.engine = CorrelationEngine(spatial_threshold_km=5.0, temporal_threshold_seconds=1800.0)

    def test_single_source_not_corroborated(self):
        result = self.engine.correlate(satellite_lat=37.5, satellite_lon=-122.0)
        self.assertFalse(result.is_corroborated)
        self.assertEqual(len(result.sources_matched), 1)

    def test_two_sources_corroborated(self):
        result = self.engine.correlate(
            satellite_lat=37.5, satellite_lon=-122.0,
            visual_lat=37.502, visual_lon=-122.001,
            temporal_confirmed=False,
        )
        self.assertTrue(result.is_corroborated)
        self.assertIn("SATELLITE", result.sources_matched)
        self.assertIn("CAMERA", result.sources_matched)

    def test_three_sources_corroborated(self):
        result = self.engine.correlate(
            satellite_lat=37.5, satellite_lon=-122.0,
            visual_lat=37.501, visual_lon=-122.0,
            temporal_confirmed=True,
        )
        self.assertTrue(result.is_corroborated)
        self.assertEqual(len(result.sources_matched), 3)

    def test_spatial_distance(self):
        result = self.engine.correlate(
            satellite_lat=37.5, satellite_lon=-122.0,
            visual_lat=37.51, visual_lon=-122.01,
        )
        self.assertIsNotNone(result.spatial_distance_km)
        self.assertLess(result.spatial_distance_km, 5.0)

    def test_spatial_mismatch(self):
        result = self.engine.correlate(
            satellite_lat=37.5, satellite_lon=-122.0,
            visual_lat=38.5, visual_lon=-121.0,  # > 5km away
        )
        self.assertTrue(result.is_corroborated)  # Still 2 sources
        self.assertGreater(result.spatial_distance_km, 5.0)

    def test_no_sources(self):
        result = self.engine.correlate()
        self.assertFalse(result.is_corroborated)
        self.assertEqual(len(result.sources_matched), 0)

    def test_explanation_exists(self):
        result = self.engine.correlate(satellite_lat=37.5, satellite_lon=-122.0)
        self.assertTrue(len(result.explanation) > 0)


if __name__ == "__main__":
    unittest.main()
