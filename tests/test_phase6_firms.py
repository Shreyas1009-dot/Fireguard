"""FIREGUARD AI - Phase 6 FIRMS Integration Tests

Tests NASA FIRMS client normalization, provider failures, stale data,
deduplication, and observation persistence.
All external services are mocked — no real NASA API calls.
"""

import json
import time
import unittest
from unittest.mock import patch, MagicMock
from ml.firms.schemas import SatelliteObservation, _calculate_freshness, FRESHNESS_FRESH, FRESHNESS_STALE
from ml.firms.client import FIRMSClient
from ml.firms.repository import ObservationRepository
from ml.firms.service import FIRMSService
from ml.firms.regions import (
    validate_bbox,
    parse_bbox,
    resolve_bbox_for_region,
    get_region,
    list_regions,
    REGIONS,
    DEFAULT_REGION_ID,
)


class TestSatelliteObservation(unittest.TestCase):

    def test_observation_creation(self):
        obs = SatelliteObservation(
            observation_id="obs_test1",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            received_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        self.assertEqual(obs.source_provider, "NASA_FIRMS")
        self.assertEqual(obs.source_type, "SATELLITE")
        self.assertIsNotNone(obs.freshness_status)

    def test_dedup_key(self):
        obs = SatelliteObservation(
            observation_id="obs_1",
            source_provider="NASA_FIRMS",
            latitude=37.12346,
            longitude=-122.67890,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:05:00Z",
        )
        key = obs.dedup_key
        self.assertIn("NASA_FIRMS", key)
        self.assertIn("37.1235", key)  # Rounded to 4 decimals

    def test_to_dict(self):
        obs = SatelliteObservation(
            observation_id="obs_dict",
            source_provider="NASA_FIRMS",
            latitude=40.0,
            longitude=-120.0,
            observed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            received_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            frp=15.5,
            confidence="high",
        )
        d = obs.to_dict()
        self.assertEqual(d["source_provider"], "NASA_FIRMS")
        self.assertEqual(d["frp"], 15.5)
        self.assertEqual(d["confidence"], "high")

    def test_freshness_calculation(self):
        recent = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        status, age = _calculate_freshness(recent)
        self.assertEqual(status, FRESHNESS_FRESH)
        self.assertLess(age, 60)


class TestFIRMSClient(unittest.TestCase):

    def test_unconfigured_client(self):
        client = FIRMSClient(map_key="")
        self.assertFalse(client.is_configured)
        self.assertEqual(client.health_status, "NOT_CONFIGURED")

    def test_configured_client(self):
        client = FIRMSClient(map_key="test_key_12345")
        self.assertTrue(client.is_configured)

    def test_fetch_unconfigured(self):
        client = FIRMSClient(map_key="")
        obs, error = client.fetch_observations()
        self.assertEqual(len(obs), 0)
        self.assertIn("not configured", error)

    def test_health_info_no_secrets(self):
        client = FIRMSClient(map_key="secret_key_xyz")
        info = client.get_health_info()
        self.assertNotIn("secret_key_xyz", str(info))
        self.assertNotIn("map_key", str(info).lower().replace("firms_map_key", ""))

    def test_csv_parsing(self):
        client = FIRMSClient(map_key="test")
        csv_data = "latitude,longitude,brightness,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti4,bright_ti5,frp,daynight\n37.5,-122.1,320.5,1.0,1.0,2026-08-01,1200,N20,VIIRS,nominal,2.0NRT,312.5,290.1,15.2,D\n"
        observations = client._parse_csv(csv_data, "VIIRS_SNPP_NRT")
        self.assertEqual(len(observations), 1)
        self.assertAlmostEqual(observations[0].latitude, 37.5, places=1)
        self.assertEqual(observations[0].source_provider, "NASA_FIRMS")
        self.assertEqual(observations[0].frp, 15.2)


class TestObservationRepository(unittest.TestCase):

    def setUp(self):
        self.repo = ObservationRepository()

    def test_save_and_retrieve(self):
        obs = SatelliteObservation(
            observation_id="obs_repo_1",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:05:00Z",
        )
        result = self.repo.save(obs)
        self.assertTrue(result)

        retrieved = self.repo.get_by_id("obs_repo_1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.latitude, 37.5)

    def test_deduplication(self):
        obs1 = SatelliteObservation(
            observation_id="obs_dup_1",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:05:00Z",
        )
        obs2 = SatelliteObservation(
            observation_id="obs_dup_2",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:10:00Z",
        )
        self.repo.save(obs1)
        result = self.repo.save(obs2)
        self.assertFalse(result)  # Duplicate suppressed
        self.assertEqual(self.repo.count(), 1)

    def test_batch_save(self):
        obs_list = [
            SatelliteObservation(
                observation_id=f"obs_batch_{i}",
                source_provider="NASA_FIRMS",
                latitude=37.0 + i * 0.1,
                longitude=-122.0,
                observed_at=f"2026-08-01T{12+i}:00:00Z",
                received_at="2026-08-01T12:05:00Z",
            ) for i in range(5)
        ]
        inserted = self.repo.save_batch(obs_list)
        self.assertEqual(inserted, 5)
        self.assertEqual(self.repo.count(), 5)


class TestFIRMSService(unittest.TestCase):

    def test_unconfigured_refresh(self):
        service = FIRMSService(client=FIRMSClient(map_key=""))
        new_count, error = service.refresh()
        self.assertEqual(new_count, 0)
        self.assertIn("not configured", error)

    def test_service_status(self):
        service = FIRMSService(client=FIRMSClient(map_key=""))
        status = service.get_status()
        self.assertIn("provider", status)
        self.assertIn("observation_count", status)


class TestFIRMSRegions(unittest.TestCase):

    def test_default_region(self):
        self.assertEqual(DEFAULT_REGION_ID, "GLOBAL")
        self.assertIn("GLOBAL", REGIONS)
        self.assertIn("UNITED_STATES", REGIONS)
        self.assertIn("OREGON_DESCHUTES", REGIONS)
        self.assertIn("CUSTOM", REGIONS)

    def test_validate_bbox(self):
        self.assertTrue(validate_bbox("-125.0,24.0,-66.5,49.5"))
        coords = parse_bbox("-125.0,24.0,-66.5,49.5")
        self.assertEqual(len(coords), 4)

        # Invalid bounds
        self.assertFalse(validate_bbox("-190.0,24.0,-66.5,49.5"))

        # South > North
        self.assertFalse(validate_bbox("-125.0,50.0,-66.5,20.0"))

    def test_resolve_region_bbox(self):
        reg_id, bbox = resolve_bbox_for_region("UNITED_STATES")
        self.assertEqual(reg_id, "UNITED_STATES")
        self.assertEqual(bbox, "-125.0,24.0,-66.5,49.5")

        reg_id, bbox = resolve_bbox_for_region("CUSTOM", "-120,35,-115,40")
        self.assertEqual(reg_id, "CUSTOM")
        self.assertEqual(bbox, "-120,35,-115,40")

    def test_bbox_filtering_in_repo(self):
        repo = ObservationRepository()
        # Oregon observation
        obs_or = SatelliteObservation(
            observation_id="obs_or_1",
            source_provider="NASA_FIRMS",
            latitude=44.0,
            longitude=-121.5,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:05:00Z",
        )
        # Florida observation
        obs_fl = SatelliteObservation(
            observation_id="obs_fl_1",
            source_provider="NASA_FIRMS",
            latitude=27.0,
            longitude=-81.5,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:05:00Z",
        )
        repo.save_batch([obs_or, obs_fl])

        # Global query returns both
        all_obs = repo.list_recent(bbox="-180.0,-90.0,180.0,90.0")
        self.assertEqual(len(all_obs), 2)

        # Oregon query returns only Oregon
        or_obs = repo.list_recent(bbox="-122.0,43.5,-121.0,44.6")
        self.assertEqual(len(or_obs), 1)
        self.assertEqual(or_obs[0].observation_id, "obs_or_1")

        # Count with bbox
        self.assertEqual(repo.count(bbox="-122.0,43.5,-121.0,44.6"), 1)
        self.assertEqual(repo.count(bbox="-180.0,-90.0,180.0,90.0"), 2)


if __name__ == "__main__":
    unittest.main()
