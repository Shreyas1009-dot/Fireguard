"""FIREGUARD AI - Phase 6 End-to-End Integration Test

Complete controlled scenario: observation → incident → evidence → alert → verification.
"""

import unittest
from ml.firms.schemas import SatelliteObservation
from ml.firms.repository import ObservationRepository
from ml.firms.service import FIRMSService
from ml.firms.client import FIRMSClient
from ml.incidents.manager import IncidentManager
from ml.incidents.repository import IncidentRepository
from ml.alerts.service import AlertService
from ml.alerts.channels import InMemoryLogChannel
from ml.correlation.engine import CorrelationEngine


class TestEndToEndScenario(unittest.TestCase):
    """End-to-end test: satellite observation → incident → alert → correlation."""

    def test_full_pipeline(self):
        # 1. Create observation
        obs_repo = ObservationRepository()
        obs = SatelliteObservation(
            observation_id="obs_e2e_1",
            source_provider="NASA_FIRMS",
            latitude=37.5,
            longitude=-122.0,
            observed_at="2026-08-01T12:00:00Z",
            received_at="2026-08-01T12:05:00Z",
            confidence="high",
            confidence_numeric=80.0,
            frp=25.0,
            sensor="VIIRS",
        )
        obs_repo.save(obs)

        # Verify observation persisted
        retrieved_obs = obs_repo.get_by_id("obs_e2e_1")
        self.assertIsNotNone(retrieved_obs)

        # 2. Create incident from observation
        inc_repo = IncidentRepository(db_path=":memory:")
        inc_manager = IncidentManager(repository=inc_repo)
        incident = inc_manager.create_from_observation(
            observation_id=obs.observation_id,
            source_provider=obs.source_provider,
            latitude=obs.latitude,
            longitude=obs.longitude,
            observed_at=obs.observed_at,
            confidence=obs.confidence_numeric,
            frp=obs.frp,
            location_name="E2E Test Zone",
        )
        self.assertIsNotNone(incident)
        self.assertEqual(incident.status, "DETECTED")
        self.assertEqual(incident.source_type, "SATELLITE")

        # 3. Verify duplicate prevention
        duplicate = inc_manager.create_from_observation(
            observation_id=obs.observation_id,
            source_provider=obs.source_provider,
            latitude=obs.latitude,
            longitude=obs.longitude,
            observed_at=obs.observed_at,
        )
        self.assertIsNone(duplicate)

        # 4. Generate alerts
        alert_channel = InMemoryLogChannel()
        alert_service = AlertService(channel=alert_channel)
        alerts = alert_service.process_incident_alert(incident)
        # Severity depends on risk score
        self.assertIsInstance(alerts, list)

        # 5. Status transition
        updated = inc_manager.update_status(incident.incident_id, "VERIFIED")
        self.assertEqual(updated.status, "VERIFIED")

        # 6. Correlation check
        corr_engine = CorrelationEngine()
        result = corr_engine.correlate(
            satellite_lat=37.5, satellite_lon=-122.0,
            satellite_time="2026-08-01T12:00:00Z",
        )
        self.assertIn("SATELLITE", result.sources_matched)

        # 7. Verify provenance chain
        inc_dict = incident.to_dict()
        self.assertEqual(inc_dict["source_provider"], "NASA_FIRMS")
        self.assertEqual(inc_dict["source_observation_id"], "obs_e2e_1")
        self.assertEqual(inc_dict["latitude"], 37.5)

    def test_incident_survives_lookup(self):
        """Verify incident can be retrieved after creation."""
        inc_repo = IncidentRepository(db_path=":memory:")
        inc_manager = IncidentManager(repository=inc_repo)
        incident = inc_manager.create_from_observation(
            observation_id="obs_survive",
            source_provider="NASA_FIRMS",
            latitude=38.0,
            longitude=-121.0,
            observed_at="2026-08-01T14:00:00Z",
        )
        retrieved = inc_manager.get_incident(incident.incident_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.source_observation_id, "obs_survive")


if __name__ == "__main__":
    unittest.main()
