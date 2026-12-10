"""FIREGUARD AI - Phase 4.4 Incident Management Unit Tests

Tests Incident creation, SQLite repository operations, legal state transitions,
and rejection of illegal status transitions.
"""

import os
import tempfile
import unittest

from ml.inference.schemas import FireEvent
from ml.incidents.schemas import (
    Incident,
    STATUS_DETECTED,
    STATUS_VERIFIED,
    STATUS_ACKNOWLEDGED,
    STATUS_RESPONDING,
    STATUS_RESOLVED
)
from ml.incidents.repository import IncidentRepository
from ml.incidents.manager import IncidentManager


class TestPhase4Incidents(unittest.TestCase):

    def setUp(self):
        """Create a fresh temporary database file for each test."""
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        self.repository = IncidentRepository(db_path=self.temp_db_path)
        self.manager = IncidentManager(repository=self.repository)

    def tearDown(self):
        """Close descriptor and remove temporary database file."""
        os.close(self.temp_db_fd)
        if os.path.exists(self.temp_db_path):
            os.remove(self.temp_db_path)

    def test_01_create_incident_from_fire_event(self):
        """Verify Incident creation from FireEvent."""
        event = FireEvent(
            event_id="evt_001",
            timestamp="2026-08-23T18:00:00Z",
            fire_detected=True,
            fire_confidence=0.88,
            smoke_confidence=0.75,
            severity="HIGH",
            risk_score=68.5,
            detection_count=2,
            location="Sector North",
            status="CONFIRMED"
        )

        incident = self.manager.create_from_fire_event(event, evidence_id="ev_001")
        self.assertIsInstance(incident, Incident)
        self.assertEqual(incident.status, STATUS_VERIFIED)
        self.assertEqual(incident.severity, "HIGH")
        self.assertEqual(incident.risk_score, 68.5)
        self.assertEqual(incident.evidence_references, ["ev_001"])

        # Retrieve from repository
        retrieved = self.repository.get_by_id(incident.incident_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.incident_id, incident.incident_id)

    def test_02_legal_status_transitions(self):
        """Verify complete legal lifecycle: VERIFIED -> ACKNOWLEDGED -> RESPONDING -> RESOLVED."""
        event = FireEvent(
            event_id="evt_002",
            timestamp="2026-08-23T18:00:00Z",
            fire_detected=True,
            fire_confidence=0.92,
            smoke_confidence=0.80,
            severity="CRITICAL",
            risk_score=85.0,
            detection_count=3,
            status="CONFIRMED"
        )
        incident = self.manager.create_from_fire_event(event)
        self.assertEqual(incident.status, STATUS_VERIFIED)

        # 1. VERIFIED -> ACKNOWLEDGED
        inc_ack = self.manager.update_status(incident.incident_id, STATUS_ACKNOWLEDGED, notes="Unit dispatched")
        self.assertEqual(inc_ack.status, STATUS_ACKNOWLEDGED)

        # 2. ACKNOWLEDGED -> RESPONDING
        inc_resp = self.manager.update_status(incident.incident_id, STATUS_RESPONDING, notes="Responders on scene")
        self.assertEqual(inc_resp.status, STATUS_RESPONDING)

        # 3. RESPONDING -> RESOLVED
        inc_res = self.manager.update_status(incident.incident_id, STATUS_RESOLVED, notes="Fire contained")
        self.assertEqual(inc_res.status, STATUS_RESOLVED)

    def test_03_rejection_of_illegal_status_transitions(self):
        """Verify illegal status transitions raise ValueError."""
        event = FireEvent(
            event_id="evt_003",
            timestamp="2026-08-23T18:00:00Z",
            fire_detected=True,
            fire_confidence=0.70,
            smoke_confidence=0.50,
            severity="MODERATE",
            risk_score=45.0,
            detection_count=1,
            status="UNCONFIRMED"
        )
        incident = self.manager.create_from_fire_event(event)
        self.assertEqual(incident.status, STATUS_DETECTED)

        # Illegal: DETECTED -> RESPONDING directly without verification/acknowledgment
        with self.assertRaises(ValueError) as ctx:
            self.manager.update_status(incident.incident_id, STATUS_RESPONDING)
        self.assertIn("Illegal status transition", str(ctx.exception))

        # Transition to RESOLVED, then attempt transition out of RESOLVED (terminal)
        self.manager.update_status(incident.incident_id, STATUS_RESOLVED)
        with self.assertRaises(ValueError) as ctx:
            self.manager.update_status(incident.incident_id, STATUS_DETECTED)
        self.assertIn("Illegal status transition", str(ctx.exception))

    def test_04_incident_filtering(self):
        """Verify incident listing with status and risk score filters."""
        event1 = FireEvent("e1", "2026-08-23T18:00:00Z", True, 0.9, 0.8, "CRITICAL", 90.0, 2, status="CONFIRMED")
        event2 = FireEvent("e2", "2026-08-23T18:00:00Z", True, 0.4, 0.3, "LOW", 20.0, 1, status="UNCONFIRMED")

        self.manager.create_from_fire_event(event1)
        self.manager.create_from_fire_event(event2)

        all_incidents = self.manager.list_incidents()
        self.assertEqual(len(all_incidents), 2)

        high_risk = self.manager.list_incidents(min_risk_score=50.0)
        self.assertEqual(len(high_risk), 1)
        self.assertEqual(high_risk[0].severity, "CRITICAL")


if __name__ == "__main__":
    unittest.main()
