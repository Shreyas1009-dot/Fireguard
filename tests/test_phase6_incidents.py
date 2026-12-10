"""FIREGUARD AI - Phase 6 Incident Tests

Tests incident creation from observations, duplicate prevention,
provenance chain, and lifecycle management.
"""

import unittest
from ml.incidents.manager import IncidentManager
from ml.incidents.repository import IncidentRepository
from ml.incidents.schemas import STATUS_DETECTED, STATUS_VERIFIED


class TestIncidentFromObservation(unittest.TestCase):

    def setUp(self):
        self.repo = IncidentRepository(db_path=":memory:")
        self.manager = IncidentManager(repository=self.repo)

    def test_create_from_observation(self):
        incident = self.manager.create_from_observation(
            observation_id="obs_test_1",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
            confidence=75.0,
            frp=20.0,
            location_name="Test Fire Zone",
        )
        self.assertIsNotNone(incident)
        self.assertEqual(incident.status, STATUS_DETECTED)  # NOT verified
        self.assertEqual(incident.source_type, "SATELLITE")
        self.assertEqual(incident.source_provider, "NASA_FIRMS")
        self.assertEqual(incident.source_observation_id, "obs_test_1")
        self.assertEqual(incident.latitude, 37.5)

    def test_duplicate_prevention(self):
        self.manager.create_from_observation(
            observation_id="obs_dup",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
        )
        # Second creation should return None
        duplicate = self.manager.create_from_observation(
            observation_id="obs_dup",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
        )
        self.assertIsNone(duplicate)

    def test_satellite_observation_not_verified(self):
        """Satellite observation alone should NOT create a VERIFIED incident."""
        incident = self.manager.create_from_observation(
            observation_id="obs_status",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
        )
        self.assertEqual(incident.status, STATUS_DETECTED)
        self.assertNotEqual(incident.status, STATUS_VERIFIED)

    def test_provenance_preserved(self):
        incident = self.manager.create_from_observation(
            observation_id="obs_provenance",
            source_provider="NASA_FIRMS",
            latitude=38.0,
            longitude=-121.5,
            observed_at="2026-08-01T14:00:00Z",
            confidence=80.0,
        )
        d = incident.to_dict()
        self.assertEqual(d["source_type"], "SATELLITE")
        self.assertEqual(d["source_provider"], "NASA_FIRMS")
        self.assertEqual(d["source_observation_id"], "obs_provenance")
        self.assertEqual(d["latitude"], 38.0)

    def test_lifecycle_transitions(self):
        incident = self.manager.create_from_observation(
            observation_id="obs_lifecycle",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
        )
        # DETECTED -> VERIFIED
        updated = self.manager.update_status(incident.incident_id, "VERIFIED")
        self.assertEqual(updated.status, "VERIFIED")

        # VERIFIED -> ACKNOWLEDGED
        updated = self.manager.update_status(incident.incident_id, "ACKNOWLEDGED")
        self.assertEqual(updated.status, "ACKNOWLEDGED")

        # ACKNOWLEDGED -> RESOLVED
        updated = self.manager.update_status(incident.incident_id, "RESOLVED")
        self.assertEqual(updated.status, "RESOLVED")


if __name__ == "__main__":
    unittest.main()
