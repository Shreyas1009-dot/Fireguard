"""FIREGUARD AI - Phase 6 Persistence Tests

Tests database creation, observation/incident/evidence persistence,
and restart survival behavior.
"""

import os
import tempfile
import unittest

from ml.incidents.repository import IncidentRepository
from ml.incidents.schemas import Incident
from ml.evidence.repository import EvidenceRepository
from ml.evidence.schemas import EvidenceRecord
from ml.firms.repository import ObservationRepository
from ml.firms.schemas import SatelliteObservation


class TestIncidentPersistence(unittest.TestCase):

    def test_in_memory_persistence(self):
        repo = IncidentRepository(db_path=":memory:")
        inc = Incident(
            incident_id="inc_persist_1",
            created_at="2026-08-01T12:00:00Z",
            updated_at="2026-08-01T12:00:00Z",
            status="DETECTED",
            severity="HIGH",
            risk_score=75.0,
            fire_confidence=0.85,
            smoke_confidence=0.2,
            detection_count=3,
            location="Test Location",
            latitude=37.5,
            longitude=-122.0,
            source_type="SATELLITE",
            source_provider="NASA_FIRMS",
        )
        repo.save(inc)
        retrieved = repo.get_by_id("inc_persist_1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.latitude, 37.5)
        self.assertEqual(retrieved.source_type, "SATELLITE")

    def test_file_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            # Write
            repo1 = IncidentRepository(db_path=db_path)
            inc = Incident(
                incident_id="inc_file_1",
                created_at="2026-08-01T12:00:00Z",
                updated_at="2026-08-01T12:00:00Z",
                status="DETECTED",
                severity="MODERATE",
                risk_score=45.0,
                fire_confidence=0.6,
                smoke_confidence=0.3,
                detection_count=2,
            )
            repo1.save(inc)

            # Re-open (simulates restart)
            repo2 = IncidentRepository(db_path=db_path)
            retrieved = repo2.get_by_id("inc_file_1")
            self.assertIsNotNone(retrieved)
            self.assertEqual(retrieved.severity, "MODERATE")

    def test_find_by_observation_id(self):
        repo = IncidentRepository(db_path=":memory:")
        inc = Incident(
            incident_id="inc_obs_1",
            created_at="2026-08-01T12:00:00Z",
            updated_at="2026-08-01T12:00:00Z",
            status="DETECTED",
            severity="LOW",
            risk_score=20.0,
            fire_confidence=0.4,
            smoke_confidence=0.1,
            detection_count=1,
            source_observation_id="obs_xyz",
        )
        repo.save(inc)
        found = repo.find_by_observation_id("obs_xyz")
        self.assertIsNotNone(found)
        self.assertEqual(found.incident_id, "inc_obs_1")


class TestEvidencePersistence(unittest.TestCase):

    def test_evidence_save_and_retrieve(self):
        repo = EvidenceRepository(db_path=":memory:")
        ev = EvidenceRecord(
            evidence_id="ev_persist_1",
            incident_id="inc_1",
            timestamp="2026-08-01T12:00:00Z",
            image_ref="test.jpg",
            bounding_boxes=[{"class_id": 0, "confidence": 0.9}],
            fire_confidence=0.9,
            smoke_confidence=0.1,
            risk_score=80.0,
            severity="HIGH",
            source_type="CAMERA",
            model_version="yolo26n_dfire_best",
            is_demo=False,
        )
        repo.save(ev)
        retrieved = repo.get_by_id("ev_persist_1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.source_type, "CAMERA")
        self.assertFalse(retrieved.is_demo)

    def test_list_for_incident(self):
        repo = EvidenceRepository(db_path=":memory:")
        for i in range(3):
            repo.save(EvidenceRecord(
                evidence_id=f"ev_list_{i}",
                incident_id="inc_target",
                timestamp="2026-08-01T12:00:00Z",
                image_ref=f"frame_{i}.jpg",
                bounding_boxes=[],
                fire_confidence=0.7,
                smoke_confidence=0.2,
                risk_score=60.0,
                severity="HIGH",
            ))
        results = repo.list_for_incident("inc_target")
        self.assertEqual(len(results), 3)


class TestObservationPersistence(unittest.TestCase):

    def test_observation_count(self):
        repo = ObservationRepository()
        for i in range(10):
            repo.save(SatelliteObservation(
                observation_id=f"obs_count_{i}",
                source_provider="NASA_FIRMS",
                latitude=37.0 + i * 0.1,
                longitude=-122.0,
                observed_at=f"2026-08-01T{12+i}:00:00Z",
                received_at="2026-08-01T13:00:00Z",
            ))
        self.assertEqual(repo.count(), 10)


if __name__ == "__main__":
    unittest.main()
